import logging

from sqlalchemy.orm import Session

from app.config import get_settings
from app.services.ollama_service import OllamaService

logger = logging.getLogger(__name__)
settings = get_settings()

SIMILARITY_THRESHOLD = 0.75
MAX_RESULTS = 3


class MemoryService:
    """Level-2 semantic memory via ChromaDB. Optional: core app works without it."""

    def __init__(self, db: Session, ollama: OllamaService | None = None):
        self.db = db
        self.ollama = ollama or OllamaService()
        self.enabled = settings.chroma_enabled
        self._client = None
        self._collection = None

    def _get_collection(self):
        if self._collection is not None or not self.enabled:
            return self._collection
        try:
            import chromadb  # optional dependency
            self._client = chromadb.PersistentClient(path=settings.chroma_path)
            self._collection = self._client.get_or_create_collection("email_memory")
        except Exception as e:
            logger.warning("ChromaDB unavailable, semantic memory disabled: %s", e)
            self.enabled = False
        return self._collection

    async def store_email(self, email_id: int, sender: str, subject: str, body: str) -> None:
        col = self._get_collection()
        if col is None:
            return
        text = f"From: {sender}\nSubject: {subject}\n{(body or '')[:2000]}"
        try:
            embedding = await self.ollama.embed(text)
            col.add(
                ids=[f"email-{email_id}"],
                embeddings=[embedding],
                documents=[text],
                metadatas=[{"email_id": email_id}],
            )
        except Exception as e:
            logger.warning("Failed to store memory for email %s: %s", email_id, e)

    async def retrieve(self, query_text: str) -> list[str]:
        col = self._get_collection()
        if col is None or col.count() == 0:
            return []
        try:
            embedding = await self.ollama.embed(query_text)
            results = col.query(
                query_embeddings=[embedding],
                n_results=MAX_RESULTS,
                include=["documents", "distances"],
            )
            docs = results.get("documents", [[]])[0]
            dists = results.get("distances", [[]])[0]
            out = []
            for doc, dist in zip(docs, dists):
                # cosine distance -> similarity
                if 1 - dist >= SIMILARITY_THRESHOLD:
                    out.append(doc)
            return out
        except Exception as e:
            logger.warning("Semantic retrieval failed: %s", e)
            return []

    def delete_email(self, email_id: int) -> None:
        col = self._get_collection()
        if col is not None:
            try:
                col.delete(ids=[f"email-{email_id}"])
            except Exception:
                pass
