"""Journal entry parsers for various formats."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path


@dataclass
class JournalEntry:
    """A single journal entry with metadata."""
    text: str
    source_file: str
    date: date | None = None
    title: str = ""
    tags: list[str] = field(default_factory=list)
    mood: str = ""

    @property
    def metadata(self) -> dict:
        meta = {"source": self.source_file}
        if self.date:
            meta["date"] = self.date.isoformat()
        if self.title:
            meta["title"] = self.title
        if self.tags:
            meta["tags"] = ",".join(self.tags)
        if self.mood:
            meta["mood"] = self.mood
        return meta


# Common date patterns found in journals
DATE_PATTERNS = [
    (r"(\d{4}-\d{2}-\d{2})", "%Y-%m-%d"),
    (r"(\d{2}/\d{2}/\d{4})", "%m/%d/%Y"),
    (r"(\d{2}-\d{2}-\d{4})", "%m-%d-%Y"),
    (r"((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})", "%B %d, %Y"),
    (r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4})", "%b %d, %Y"),
]


def extract_date(text: str, filename: str = "") -> date | None:
    """Try to extract a date from text or filename."""
    for source in [filename, text[:200]]:
        for pattern, fmt in DATE_PATTERNS:
            if match := re.search(pattern, source):
                try:
                    return datetime.strptime(match.group(1).replace(",", ""), fmt.replace(",", "")).date()
                except ValueError:
                    continue
    return None


def parse_text_file(path: Path) -> list[JournalEntry]:
    """Parse a plain text or markdown file into journal entries."""
    content = path.read_text(encoding="utf-8", errors="replace")
    filename = path.stem

    # Check if the file contains multiple dated entries (common journal format)
    # Split on date-like headers
    date_header_pattern = r"^(?:#{1,3}\s+)?(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})"
    splits = re.split(f"({date_header_pattern})", content, flags=re.MULTILINE)

    entries = []
    if len(splits) > 2:
        # File has multiple dated entries
        i = 0
        # Handle any preamble text before the first date
        if splits[0].strip():
            entries.append(JournalEntry(
                text=splits[0].strip(),
                source_file=str(path),
                date=extract_date("", filename),
            ))
            i = 1
        while i < len(splits) - 1:
            date_str = splits[i].strip() if i < len(splits) else ""
            body = splits[i + 1].strip() if i + 1 < len(splits) else ""
            # Skip duplicate capture groups
            if not body and i + 2 < len(splits):
                body = splits[i + 2].strip()
                i += 3
            else:
                i += 2
            if body:
                entry_date = extract_date(date_str)
                entries.append(JournalEntry(
                    text=f"{date_str}\n{body}" if date_str else body,
                    source_file=str(path),
                    date=entry_date,
                ))
    else:
        # Single entry file
        entries.append(JournalEntry(
            text=content.strip(),
            source_file=str(path),
            date=extract_date(content, filename),
            title=filename,
        ))

    return entries


def parse_json_file(path: Path) -> list[JournalEntry]:
    """Parse a JSON journal export (Day One style or simple array)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = []

    # Handle Day One export format
    if isinstance(data, dict) and "entries" in data:
        items = data["entries"]
    elif isinstance(data, list):
        items = data
    else:
        items = [data]

    for item in items:
        text = item.get("text") or item.get("content") or item.get("body") or ""
        if not text:
            continue

        entry_date = None
        for date_key in ["creationDate", "date", "created_at", "timestamp"]:
            if date_str := item.get(date_key):
                entry_date = extract_date(str(date_str))
                if not entry_date:
                    try:
                        entry_date = datetime.fromisoformat(str(date_str).replace("Z", "+00:00")).date()
                    except (ValueError, TypeError):
                        pass
                if entry_date:
                    break

        entries.append(JournalEntry(
            text=text,
            source_file=str(path),
            date=entry_date,
            title=item.get("title", ""),
            tags=item.get("tags", []),
            mood=item.get("mood", ""),
        ))

    return entries


def parse_pdf_file(path: Path) -> list[JournalEntry]:
    """Parse a PDF file into journal entries."""
    try:
        import fitz  # pymupdf
    except ImportError:
        raise ImportError(
            "PDF support requires pymupdf. Install with: pip install 'sol[pdf]'"
        )

    doc = fitz.open(str(path))
    full_text = []
    for page in doc:
        full_text.append(page.get_text())
    doc.close()

    content = "\n".join(full_text).strip()
    if not content:
        return []

    return [JournalEntry(
        text=content,
        source_file=str(path),
        date=extract_date(content, path.stem),
        title=path.stem,
    )]


PARSERS = {
    ".txt": parse_text_file,
    ".md": parse_text_file,
    ".json": parse_json_file,
    ".pdf": parse_pdf_file,
}


def parse_file(path: Path) -> list[JournalEntry]:
    """Parse a file into journal entries based on its extension."""
    suffix = path.suffix.lower()
    if parser := PARSERS.get(suffix):
        return parser(path)
    raise ValueError(f"Unsupported file format: {suffix}")
