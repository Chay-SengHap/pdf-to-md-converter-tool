import re


def selected_pages(value: str, total: int) -> list[int]:
    if not value.strip():
        return list(range(1, total + 1))
    match = re.fullmatch(r"([1-9][0-9]{0,2})(?:\s*-\s*([1-9][0-9]{0,2}))?", value.strip())
    if not match:
        raise ValueError("Invalid page range")
    first, last = int(match[1]), int(match[2] or match[1])
    if first > last or last > total:
        raise ValueError("Page range outside document")
    return list(range(first, last + 1))
