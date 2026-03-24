"""Smart text chunking for journal entries."""

from dataclasses import dataclass

from sol.ingestion.parser import JournalEntry


@dataclass
class Chunk:
    """A chunk of text with metadata, ready for embedding."""
    text: str
    metadata: dict
    chunk_index: int


def chunk_entry(
    entry: JournalEntry,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
) -> list[Chunk]:
    """Split a journal entry into overlapping chunks.

    Uses paragraph-aware splitting to avoid cutting mid-sentence.
    """
    text = entry.text.strip()
    if not text:
        return []

    # If the entry is short enough, return as single chunk
    words = text.split()
    if len(words) <= chunk_size:
        return [Chunk(text=text, metadata=entry.metadata, chunk_index=0)]

    # Split by paragraphs first
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks = []
    current_words: list[str] = []
    chunk_idx = 0

    for para in paragraphs:
        para_words = para.split()

        # If adding this paragraph would exceed chunk size, finalize current chunk
        if current_words and len(current_words) + len(para_words) > chunk_size:
            chunk_text = " ".join(current_words)
            chunks.append(Chunk(
                text=chunk_text,
                metadata=entry.metadata,
                chunk_index=chunk_idx,
            ))
            chunk_idx += 1

            # Keep overlap from end of current chunk
            if chunk_overlap > 0:
                current_words = current_words[-chunk_overlap:]
            else:
                current_words = []

        current_words.extend(para_words)

        # If current words exceed chunk size (single large paragraph), force split
        while len(current_words) > chunk_size:
            chunk_text = " ".join(current_words[:chunk_size])
            chunks.append(Chunk(
                text=chunk_text,
                metadata=entry.metadata,
                chunk_index=chunk_idx,
            ))
            chunk_idx += 1
            current_words = current_words[chunk_size - chunk_overlap:]

    # Don't forget the last chunk
    if current_words:
        chunk_text = " ".join(current_words)
        chunks.append(Chunk(
            text=chunk_text,
            metadata=entry.metadata,
            chunk_index=chunk_idx,
        ))

    return chunks
