import subprocess

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def sample_pdf(*streams: bytes) -> bytes:
    kids = " ".join(f"{4 + 2 * index} 0 R" for index in range(len(streams)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {len(streams)} /Kids [{kids}] >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>",
    ]
    for stream in streams:
        target = len(objects) + 2
        objects.append(
            (
                "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {target} 0 R >>"
            ).encode()
        )
        objects.append(
            f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream"
        )
    content = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(content))
        content.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(content)
    content.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        content.extend(f"{offset:010d} 00000 n \n".encode())
    content.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n"
        ).encode()
    )
    return bytes(content)


def upload(pdf: bytes, filename: str = "report.pdf"):
    return client.post(
        "/api/v1/convert", files={"file": (filename, pdf, "application/pdf")}
    )


def test_converts_heading_unicode_lists_and_warns_about_blank_page():
    page = (
        b"BT /F1 24 Tf 72 720 Td (Report) Tj ET\n"
        b"BT /F1 12 Tf 72 690 Td (Caf\\351 and sample body text.) Tj ET\n"
        b"BT /F1 12 Tf 72 670 Td (- One item) Tj ET"
    )
    empty_grid = b"72 600 180 60 re 162 600 m 162 660 l 72 630 m 252 630 l S"
    response = upload(sample_pdf(page, empty_grid), "../report.pdf")
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["filename"] == "report.md"
    assert data["page_count"] == 2
    assert data["warnings"][0]["pages"] == [2]
    assert data["markdown"] == "# Report\n\nCafé and sample body text.\n\n- One item\n"


def test_extracts_simple_table_once_in_reading_order():
    page = (
        b"BT /F1 12 Tf 72 700 Td (Before) Tj ET\n"
        b"72 600 180 60 re 162 600 m 162 660 l 72 630 m 252 630 l S\n"
        b"BT /F1 12 Tf 80 641 Td (Item) Tj ET\n"
        b"BT /F1 12 Tf 170 641 Td (Count) Tj ET\n"
        b"BT /F1 12 Tf 80 611 Td (Pens) Tj ET\n"
        b"BT /F1 12 Tf 170 611 Td (3) Tj ET\n"
        b"BT /F1 12 Tf 72 575 Td (After) Tj ET"
    )
    response = upload(sample_pdf(page))
    assert response.status_code == 200, response.text
    assert response.json()["markdown"] == (
        "Before\n\n| Item | Count |\n| --- | --- |\n| Pens | 3 |\n\nAfter\n"
    )


def test_rejects_missing_non_pdf_corrupt_blank_and_excess_pages():
    cases = [
        (client.post("/api/v1/convert"), 422, "INVALID_UPLOAD"),
        (upload(b"not a PDF"), 415, "UNSUPPORTED_FILE_TYPE"),
        (upload(b"%PDF-1.4\n"), 422, "INVALID_PDF"),
        (upload(sample_pdf(b"")), 422, "OCR_REQUIRED"),
        (upload(sample_pdf(*([b""] * 51))), 413, "PAGE_LIMIT_EXCEEDED"),
        (upload(b" " * (10 * 1024 * 1024 + 1)), 413, "FILE_TOO_LARGE"),
    ]
    for response, status, code in cases:
        assert response.status_code == status, response.text
        assert response.json()["error"]["code"] == code, response.text


def test_timeout_releases_conversion_slot(monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("worker", 30)

    monkeypatch.setattr("app.routes.convert.subprocess.run", timeout)
    for _ in range(3):
        response = upload(sample_pdf(b""))
        assert response.status_code == 504, response.text
