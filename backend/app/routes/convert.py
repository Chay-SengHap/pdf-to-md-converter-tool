import json
import logging
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from anyio import CapacityLimiter, WouldBlock, fail_after
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException
from starlette.requests import ClientDisconnect

MAX_FILE = 10 * 1024 * 1024
slots = CapacityLimiter(2)
logger = logging.getLogger(__name__)
router = APIRouter(tags=["conversion"])
errors = {
    "FILE_TOO_LARGE": (413, "Choose a PDF no larger than 10 MiB."),
    "PAGE_LIMIT_EXCEEDED": (413, "Choose a PDF with 50 pages or fewer."),
    "OUTPUT_TOO_LARGE": (413, "The Markdown is too large. Try a smaller PDF."),
    "UNSUPPORTED_FILE_TYPE": (415, "Choose a PDF file."),
    "INVALID_UPLOAD": (422, "Upload exactly one PDF."),
    "INVALID_PDF": (422, "This PDF could not be read. Try exporting it again."),
    "ENCRYPTED_PDF": (422, "Unlock the PDF before uploading it."),
    "OCR_REQUIRED": (422, "No selectable text was found. Run OCR on the PDF first."),
    "SERVER_BUSY": (503, "The converter is busy. Try again shortly."),
    "CONVERSION_TIMEOUT": (504, "The request took too long. Try a smaller PDF."),
    "CONVERSION_FAILED": (500, "Conversion failed. Please try again."),
}


class Warning(BaseModel):
    code: str
    pages: list[int]
    message: str


class Conversion(BaseModel):
    filename: str
    markdown: str
    page_count: int
    warnings: list[Warning]


def error(code: str, request_id: str) -> JSONResponse:
    status, message = errors[code]
    headers = {"Cache-Control": "no-store"}
    if status == 503:
        headers["Retry-After"] = "5"
    return JSONResponse(
        {"error": {"code": code, "message": message, "request_id": request_id}},
        status_code=status,
        headers=headers,
    )


def run_conversion(data: bytes) -> dict:
    with TemporaryDirectory(prefix="pdf-to-md-") as directory:
        source = Path(directory) / "input.pdf"
        output = Path(directory) / "output.json"
        source.write_bytes(data)
        subprocess.run(
            [sys.executable, "-m", "app.convert_worker", str(source), str(output)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        return json.loads(output.read_text(encoding="utf-8"))


@router.post(
    "/convert",
    response_model=Conversion,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }
                },
            },
        }
    },
)
async def convert(request: Request) -> JSONResponse:
    request_id = uuid4().hex
    try:
        slots.acquire_nowait()
    except WouldBlock:
        return error("SERVER_BUSY", request_id)
    try:
        with fail_after(30):
            async with request.form(max_files=1, max_fields=0) as form:
                upload = form.get("file")
                if not isinstance(upload, UploadFile):
                    return error("INVALID_UPLOAD", request_id)
                if upload.size is not None and upload.size > MAX_FILE:
                    return error("FILE_TOO_LARGE", request_id)
                data = await upload.read(MAX_FILE + 1)
                filename = (upload.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
        if len(data) > MAX_FILE:
            return error("FILE_TOO_LARGE", request_id)
        if not data.startswith(b"%PDF-"):
            return error("UNSUPPORTED_FILE_TYPE", request_id)
        result = await run_in_threadpool(run_conversion, data)
        if code := result.get("error"):
            return error(code, request_id)
        stem = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', "", Path(filename).stem)
        safe_stem = stem[:100].strip(" .") or "converted"
        if re.fullmatch(
            r"(?i)(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])", safe_stem.split(".")[0]
        ):
            safe_stem = "converted"
        payload = Conversion(filename=f"{safe_stem}.md", **result)
        return JSONResponse(payload.model_dump(), headers={"Cache-Control": "no-store"})
    except HTTPException as exc:
        return error(
            "FILE_TOO_LARGE" if exc.status_code == 413 else "INVALID_UPLOAD", request_id
        )
    except ClientDisconnect:
        return error("INVALID_UPLOAD", request_id)
    except (TimeoutError, subprocess.TimeoutExpired):
        return error("CONVERSION_TIMEOUT", request_id)
    except (subprocess.SubprocessError, OSError, ValueError):
        logger.warning("Conversion worker failed request_id=%s", request_id)
        return error("CONVERSION_FAILED", request_id)
    finally:
        slots.release()
