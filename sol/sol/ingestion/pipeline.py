"""Journal ingestion orchestrator."""

from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from sol.ingestion.chunker import Chunk, chunk_entry
from sol.ingestion.parser import JournalEntry, parse_file

console = Console()


class IngestPipeline:
    """Orchestrates journal ingestion: parse -> chunk -> store."""

    def __init__(self, config: dict):
        self.config = config
        ing_cfg = config["ingestion"]
        self.journals_dir = Path(ing_cfg["journals_dir"]).expanduser()
        self.supported_formats = set(ing_cfg["supported_formats"])
        self.chunk_size = ing_cfg.get("chunk_size", 512)
        self.chunk_overlap = ing_cfg.get("chunk_overlap", 64)

    def discover_files(self) -> list[Path]:
        """Find all journal files in the journals directory."""
        if not self.journals_dir.exists():
            console.print(f"[yellow]Journals directory not found: {self.journals_dir}[/yellow]")
            return []

        files = []
        for fmt in self.supported_formats:
            files.extend(self.journals_dir.rglob(f"*{fmt}"))
        return sorted(files)

    def ingest(self, vector_store) -> dict:
        """Run the full ingestion pipeline.

        Returns stats about what was ingested.
        """
        files = self.discover_files()
        if not files:
            console.print("[yellow]No journal files found.[/yellow]")
            return {"files": 0, "entries": 0, "chunks": 0}

        stats = {"files": 0, "entries": 0, "chunks": 0, "errors": []}
        all_chunks: list[Chunk] = []

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Ingesting journals...", total=len(files))

            for file_path in files:
                progress.update(task, description=f"Parsing {file_path.name}...")
                try:
                    entries = parse_file(file_path)
                    stats["files"] += 1
                    stats["entries"] += len(entries)

                    for entry in entries:
                        chunks = chunk_entry(
                            entry,
                            chunk_size=self.chunk_size,
                            chunk_overlap=self.chunk_overlap,
                        )
                        all_chunks.extend(chunks)

                except Exception as e:
                    stats["errors"].append(f"{file_path.name}: {e}")
                    console.print(f"[red]Error parsing {file_path.name}: {e}[/red]")

                progress.advance(task)

        # Batch insert into vector store
        if all_chunks:
            console.print(f"Storing {len(all_chunks)} chunks in vector database...")
            vector_store.add_chunks(all_chunks)
            stats["chunks"] = len(all_chunks)

        return stats
