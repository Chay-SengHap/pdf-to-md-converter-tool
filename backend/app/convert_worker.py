import json
import re
import sys
from pathlib import Path
from statistics import median

from app.selection import selected_pages

import pdfplumber
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfminer.pdfexceptions import PDFException
from pdfplumber.utils.exceptions import PdfminerException

MAX_PAGES = 50
MAX_OUTPUT = 5 * 1024 * 1024


def literal(text: str) -> str:
    return re.sub(r"([\\\x60*_{}\[\]<>#~|&])", r"\\\1", text)


def page_blocks(page) -> list:
    tables = []
    for table in page.find_tables():
        rows = table.extract()
        if len(rows) < 2 or len(rows[0]) < 2:
            continue
        cells = [
            [literal(" ".join((cell or "").split())) for cell in row] for row in rows
        ]
        if not any(cell for row in cells for cell in row):
            continue
        cells.insert(1, ["---"] * len(cells[0]))
        tables.append(
            (table.bbox, "\n".join("| " + " | ".join(row) + " |" for row in cells))
        )

    text_page = page
    if tables:
        text_page = page.filter(
            lambda obj: (
                obj["object_type"] != "char"
                or not any(
                    left <= (obj["x0"] + obj["x1"]) / 2 <= right
                    and top <= (obj["top"] + obj["bottom"]) / 2 <= bottom
                    for (left, top, right, bottom), _ in tables
                )
            )
        )
    lines = text_page.extract_text_lines()
    sizes = [
        char["size"] for line in lines for char in line["chars"] if char["text"].strip()
    ]
    normal_size = median(sizes) if sizes else 0
    blocks = [(box[1], box[0], text, "table", 0) for box, text in tables]
    for line in lines:
        text = line["text"].strip()
        if not text:
            continue
        chars = line["chars"]
        size = median(char["size"] for char in chars)
        bullet = re.match(r"^[•●▪–-]\s+(.+)", text)
        ordered = re.match(r"^(\d+[.)])\s+(.+)", text)
        # shortcut: infer headings from font size until complex layouts are supported.
        if size >= normal_size * 1.25 and len(text) <= 120:
            content, kind = (
                ("# " if size >= normal_size * 1.55 else "## ") + literal(text),
                "heading",
            )
        elif bullet:
            content, kind = "- " + literal(bullet[1]), "list"
        elif ordered:
            content, kind = ordered[1] + " " + literal(ordered[2]), "list"
        else:
            content, kind = literal(text), "text"
            content = re.sub(r"^([+=-]|[0-9]+\.)", r"\\\1", content)
            if all(
                "bold" in char["fontname"].lower()
                for char in chars
                if char["text"].strip()
            ):
                content = f"**{content}**"
        blocks.append((line["top"], line["x0"], content, kind, line["bottom"]))

    return sorted(blocks)


def render_blocks(blocks: list) -> str:
    output = []
    last_kind, last_bottom = "", 0
    for top, _, content, kind, bottom in blocks:
        if output and (
            kind != last_kind
            or kind in {"heading", "table"}
            or (kind == "text" and top - last_bottom > 9)
        ):
            output.append("")
        output.append(content)
        last_kind, last_bottom = kind, bottom
    return "\n".join(output)


def joined(parts: list[str]) -> str:
    return "\n\n".join(part for part in parts if part.strip()) + "\n"


def write_result(path: Path, result: dict) -> None:
    data = json.dumps(result, ensure_ascii=False)
    if len(data.encode("utf-8")) > MAX_OUTPUT:
        data = json.dumps({"error": "OUTPUT_TOO_LARGE"})
    temporary = path.with_suffix(".tmp")
    temporary.write_text(data, encoding="utf-8")
    temporary.replace(path)


def convert(path: Path, page_range: str = "", checkpoint: Path | None = None) -> dict:
    try:
        with pdfplumber.open(path) as pdf:
            if pdf.doc.encryption:
                return {"error": "ENCRYPTED_PDF"}
            pages = pdf.pages
            if not pages:
                return {"error": "INVALID_PDF"}
            if len(pages) > MAX_PAGES:
                return {"error": "PAGE_LIMIT_EXCEEDED"}
            try:
                selection = selected_pages(page_range, len(pages))
            except ValueError:
                return {"error": "INVALID_PAGE_RANGE"}
            extracted, margin_keys, output_bytes = {}, {}, 0
            # Selected pages finish first so a baseline timeout can keep their output.
            order = selection + [n for n in range(1, len(pages) + 1) if n not in selection]
            result = None
            for index, number in enumerate(order):
                page = pages[number - 1]
                try:
                    blocks = page_blocks(page)
                    keys = {}
                    for block_index, block in enumerate(blocks):
                        top, _, text, kind, bottom = block
                        if kind != "text":
                            continue
                        location = "header" if top < page.height * 0.08 else (
                            "footer" if bottom > page.height * 0.92 else ""
                        )
                        if location:
                            keys[block_index] = (text, location, round(top / page.height * 100))
                    margin_keys[number] = keys
                    extracted[number] = blocks
                    markdown = render_blocks(blocks)
                finally:
                    page.close()
                output_bytes += len(markdown.encode("utf-8")) + 2
                if output_bytes > MAX_OUTPUT:
                    return result or {"error": "OUTPUT_TOO_LARGE"}
                if index + 1 == len(selection):
                    selected = [
                        {"page_number": n, "markdown": render_blocks(extracted[n]),
                         "cleaned_markdown": render_blocks(extracted[n])}
                        for n in selection
                    ]
                    missing = [p["page_number"] for p in selected if not p["markdown"].strip()]
                    if len(missing) == len(selection):
                        return {"error": "OCR_REQUIRED"}
                    result = {
                        "markdown": joined([p["markdown"] for p in selected]),
                        "page_count": len(pages), "selected_pages": selection,
                        "pages": selected, "baseline_markdown": None,
                        "cleanup_candidates": [],
                        "warnings": [{"code": "NO_EXTRACTABLE_TEXT", "pages": missing,
                                      "message": "Pages without text may need OCR."}]
                        if missing else [],
                    }
                    if checkpoint:
                        write_result(checkpoint, result)

            occurrences = {}
            for number, keys in margin_keys.items():
                for key in set(keys.values()):
                    occurrences.setdefault(key, []).append(number)
            # shortcut: exact margin text/position on >=3 and >=60% of pages;
            # variable page numbers and alternating headers need later corpus evaluation.
            repeated = {key for key, numbers in occurrences.items()
                        if len(numbers) >= max(3, (len(pages) * 3 + 4) // 5)}
            for selected in result["pages"]:
                number = selected["page_number"]
                selected["cleaned_markdown"] = render_blocks([
                    block for i, block in enumerate(extracted[number])
                    if margin_keys[number].get(i) not in repeated
                ])
            result["baseline_markdown"] = joined([
                render_blocks(extracted[n]) for n in range(1, len(pages) + 1)
            ])
            result["cleanup_candidates"] = [
                {"text": key[0], "location": key[1],
                 "pages": sorted(n for n in occurrences[key] if n in selection)}
                for key in sorted(repeated)
                if any(n in selection for n in occurrences[key])
            ]
            return result
    except (PDFPasswordIncorrect, PdfminerException) as exc:
        if isinstance(exc, PDFPasswordIncorrect) or isinstance(
            exc.__context__, PDFPasswordIncorrect
        ):
            return {"error": "ENCRYPTED_PDF"}
        return {"error": "INVALID_PDF"}
    except (PDFException, ValueError, TypeError, KeyError, IndexError, EOFError):
        return {"error": "INVALID_PDF"}


if __name__ == "__main__":
    target = Path(sys.argv[2])
    result = convert(Path(sys.argv[1]), sys.argv[3] if len(sys.argv) > 3 else "", target)
    write_result(target, result)
