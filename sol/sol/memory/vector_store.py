"""ChromaDB-based vector store for journal entries."""

from __future__ import annotations

import hashlib
from pathlib import Path

import chromadb
from chromadb.config import Settings

from sol.ingestion.chunker import Chunk


class VectorStore:
    """Wraps ChromaDB for storing and retrieving journal chunks."""

    def __init__(self, config: dict):
        vs_cfg = config["vector_store"]
        db_path = str(Path(vs_cfg["path"]).expanduser())
        collection_name = vs_cfg.get("collection", "journal_entries")

        emb_cfg = config.get("embeddings", {})
        self.embedding_provider = emb_cfg.get("provider", "local")
        self.embedding_model = emb_cfg.get("model", "all-MiniLM-L6-v2")

        # Initialize ChromaDB with the appropriate embedding function
        self.client = chromadb.PersistentClient(
            path=db_path,
            settings=Settings(anonymized_telemetry=False),
        )

        embedding_fn = self._get_embedding_function()
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )

    def _get_embedding_function(self):
        """Get the embedding function based on config."""
        if self.embedding_provider == "ollama":
            from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
            return OllamaEmbeddingFunction(model_name=self.embedding_model)
        else:
            from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
            return SentenceTransformerEmbeddingFunction(model_name=self.embedding_model)

    def _chunk_id(self, chunk: Chunk) -> str:
        """Generate a deterministic ID for a chunk."""
        content = f"{chunk.metadata.get('source', '')}:{chunk.chunk_index}:{chunk.text[:100]}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def add_chunks(self, chunks: list[Chunk], batch_size: int = 100) -> None:
        """Add chunks to the vector store in batches."""
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            self.collection.upsert(
                ids=[self._chunk_id(c) for c in batch],
                documents=[c.text for c in batch],
                metadatas=[c.metadata for c in batch],
            )

    def search(self, query: str, n_results: int = 5, where: dict | None = None) -> list[dict]:
        """Search for relevant journal chunks.

        Returns list of dicts with 'text', 'metadata', and 'distance' keys.
        """
        kwargs = {"query_texts": [query], "n_results": min(n_results, self.collection.count() or 1)}
        if where:
            kwargs["where"] = where

        results = self.collection.query(**kwargs)

        hits = []
        if results and results["documents"]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                hits.append({"text": doc, "metadata": meta, "distance": dist})

        return hits

    def count(self) -> int:
        """Return the number of chunks stored."""
        return self.collection.count()

    def clear(self) -> None:
        """Delete all entries from the collection."""
        self.client.delete_collection(self.collection.name)
        embedding_fn = self._get_embedding_function()
        self.collection = self.client.get_or_create_collection(
            name=self.collection.name,
            embedding_function=embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )
