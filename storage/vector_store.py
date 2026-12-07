import logging
import uuid
import httpx
from typing import List, Tuple
from config import get_settings
from core.senf import SENF_PAYLOAD_KEY


logger = logging.getLogger(__name__)


class VectorStore:
    """
    Manages NL ↔ PLN atom mappings in Qdrant.

    Stores: { nl: sentence, pln: [atoms] } per ingested sentence, plus optional
    caller-supplied metadata merged into the same payload.
    Retrieves: relevant PLN atoms to use as parser context.
    """

    def __init__(self):
        cfg = get_settings()
        self._qdrant = cfg.qdrant_url
        self._ollama = cfg.ollama_url
        self._ollama_model = cfg.ollama_model
        self._collection = cfg.qdrant_collection
        self._client = httpx.Client(timeout=30)
        self._vector_size: int | None = None

    def embed(self, text: str) -> List[float]:
        try:
            resp = self._client.post(self._ollama, json={
                "model": self._ollama_model,
                "prompt": text
            })
            resp.raise_for_status()
            return resp.json()["embedding"]
        except Exception as exc:
            logger.warning("Failed to embed text with Ollama model %s: %s", self._ollama_model, exc)
            raise

    def is_qdrant_available(self) -> tuple[bool, str]:
        try:
            resp = self._client.get(f"{self._qdrant}/collections")
            resp.raise_for_status()
            return True, "ok"
        except Exception as exc:
            return False, str(exc)

    def is_ollama_available(self) -> tuple[bool, str]:
        base_url = self._ollama
        if "/api/embeddings" in base_url:
            base_url = base_url.rsplit("/api/embeddings", 1)[0]
        try:
            resp = self._client.get(base_url)
            resp.raise_for_status()
            return True, "ok"
        except Exception as exc:
            return False, str(exc)

    def _ensure_collection(self, vector_size: int):
        if self._vector_size == vector_size:
            return
        try:
            self._client.get(f"{self._qdrant}/collections/{self._collection}").raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                self._client.put(
                    f"{self._qdrant}/collections/{self._collection}",
                    json={"vectors": {"size": vector_size, "distance": "Cosine"}}
                ).raise_for_status()
            else:
                logger.warning("Failed to inspect Qdrant collection %s: %s", self._collection, e)
                raise
        self._vector_size = vector_size

    def store(
        self,
        sentence: str,
        atoms: List[str],
        vector: List[float],
        metadata: dict | None = None,
    ):
        payload = {"nl": sentence, "pln": atoms}
        if metadata:
            # Merged rather than nested so existing readers of nl/pln are
            # unaffected; callers namespace their own keys (see SENF_PAYLOAD_KEY).
            payload.update(metadata)
        self._ensure_collection(len(vector))
        self._client.put(
            f"{self._qdrant}/collections/{self._collection}/points?wait=true",
            json={"points": [{
                "id": str(uuid.uuid4()),
                "vector": vector,
                "payload": payload
            }]}
        ).raise_for_status()

    def store_many(self, records: List[dict], batch_size: int = 100) -> int:
        if not records:
            return 0
        stored = 0
        for start in range(0, len(records), batch_size):
            chunk = records[start : start + batch_size]
            points = []
            vector_size: int | None = None
            for record in chunk:
                vector = self.embed(record["nl"])
                vector_size = len(vector)
                points.append(
                    {
                        "id": str(uuid.uuid4()),
                        "vector": vector,
                        "payload": record,
                    }
                )
            if vector_size is None:
                continue
            self._ensure_collection(vector_size)
            self._client.put(
                f"{self._qdrant}/collections/{self._collection}/points?wait=true",
                json={"points": points},
            ).raise_for_status()
            stored += len(points)
        return stored

    def retrieve_context(self, text: str, top_k: int) -> Tuple[List[str], List[float]]:
        """
        Returns (context_atoms, embedding_vector).
        context_atoms: flat list of PLN atom strings from top-k similar sentences.
        """
        records, vector = self.retrieve_text_context(text, top_k)
        context = [atom for record in records for atom in record["pln"]]
        return context, vector

    def retrieve_text_context(self, text: str, top_k: int) -> Tuple[List[dict], List[float]]:
        """Retrieve atom batches with their original text, including canonical-only records."""
        vector = self.embed(text)
        self._ensure_collection(len(vector))

        resp = self._client.post(
            f"{self._qdrant}/collections/{self._collection}/points/search",
            json={"vector": vector, "limit": top_k, "with_payload": True}
        )
        if resp.status_code != 200:
            logger.warning(
                "Qdrant context retrieval failed for collection %s with status %s",
                self._collection,
                resp.status_code,
            )
            return [], vector

        records = []
        for item in resp.json().get("result", []):
            payload = item.get("payload", {})
            pln = payload.get("pln", [])
            if isinstance(pln, list):
                records.append({"nl": payload.get("nl", ""), "pln": pln})
        return records, vector

    @staticmethod
    def _senf_record(payload: dict) -> dict:
        record = {key: payload.get(key) for key in (SENF_PAYLOAD_KEY, "nl", "pln")}
        for key in ("senf_role_registry_sha256", "proof_warrants"):
            if key in payload:
                record[key] = payload[key]
        return record

    def retrieve_senf_context(self, text: str, top_k: int) -> List[dict]:
        """Return SENF records with their stored NL/PLN provenance.

        Separate from retrieve_context because the two have different consumers
        and different failure tolerance: a missing SENF blob is normal (every
        point written before SENF existed lacks one) and must not perturb the
        atom context that the parsers already depend on.
        """
        vector = self.embed(text)
        self._ensure_collection(len(vector))

        resp = self._client.post(
            f"{self._qdrant}/collections/{self._collection}/points/search",
            json={"vector": vector, "limit": top_k, "with_payload": True},
        )
        if resp.status_code != 200:
            logger.warning(
                "Qdrant SENF retrieval failed for collection %s with status %s",
                self._collection,
                resp.status_code,
            )
            return []

        records: List[dict] = []
        for item in resp.json().get("result", []):
            payload = item.get("payload", {})
            blob = payload.get(SENF_PAYLOAD_KEY)
            if isinstance(blob, dict):
                records.append(self._senf_record(payload))
        return records

    def lookup_proof_warrants(self, ids: List[str]) -> List[dict]:
        if not ids:
            return []
        response = self._client.post(
            f"{self._qdrant}/collections/{self._collection}/points/scroll",
            json={"filter": {"must": [{"key": "proof_atom_ids", "match": {"any": ids}}]},
                  "limit": 128, "with_payload": ["proof_warrants"], "with_vector": False},
        )
        response.raise_for_status()
        result = response.json()["result"]
        if result.get("next_page_offset") is not None:
            return []  # Ambiguous or truncated provenance cannot license a rule.
        return [entry for point in result["points"]
                for entry in point["payload"]["proof_warrants"] if entry["id"] in ids]

    def retrieve_senf_branch_context(self, branch_id: str, limit: int) -> List[dict]:
        """Return exact branch records without embedding-based omission."""
        if not branch_id or limit <= 0:
            return []
        resp = self._client.post(
            f"{self._qdrant}/collections/{self._collection}/points/scroll",
            json={
                "filter": {
                    "must": [{"key": "senf_branch_ids", "match": {"value": branch_id}}]
                },
                "limit": limit,
                "with_payload": True,
                "with_vector": False,
            },
        )
        if resp.status_code != 200:
            logger.warning(
                "Qdrant SENF branch retrieval failed for %s with status %s",
                branch_id,
                resp.status_code,
            )
            return []
        records = []
        for item in resp.json().get("result", {}).get("points", []):
            payload = item.get("payload", {})
            if isinstance(payload.get(SENF_PAYLOAD_KEY), dict):
                records.append(self._senf_record(payload))
        return records

    def reset(self):
        try:
            self._client.delete(f"{self._qdrant}/collections/{self._collection}")
        except Exception as exc:
            logger.warning("Failed to reset Qdrant collection %s: %s", self._collection, exc)
        self._vector_size = None

    @property
    def count(self) -> int:
        try:
            resp = self._client.get(f"{self._qdrant}/collections/{self._collection}")
            return resp.json().get("result", {}).get("points_count", 0)
        except Exception as exc:
            logger.warning("Failed to count Qdrant collection %s: %s", self._collection, exc)
            return 0

    def count_by_source(self, source: str) -> int:
        try:
            resp = self._client.post(
                f"{self._qdrant}/collections/{self._collection}/points/count",
                json={
                    "filter": {
                        "must": [
                            {"key": "source", "match": {"value": source}}
                        ]
                    }
                },
            )
            if resp.status_code != 200:
                logger.warning(
                    "Qdrant source count failed for collection %s and source %s with status %s",
                    self._collection,
                    source,
                    resp.status_code,
                )
                return 0
            return resp.json().get("result", {}).get("count", 0)
        except Exception as exc:
            logger.warning("Failed to count source %s in collection %s: %s", source, self._collection, exc)
            return 0

    def delete_by_source(self, source: str):
        try:
            self._client.post(
                f"{self._qdrant}/collections/{self._collection}/points/delete?wait=true",
                json={
                    "filter": {
                        "must": [
                            {"key": "source", "match": {"value": source}}
                        ]
                    }
                },
            ).raise_for_status()
        except Exception as exc:
            logger.warning("Failed to delete source %s from collection %s: %s", source, self._collection, exc)

    def lookup_sources_by_atoms(
        self, atoms: List[str], max_atoms: int = 30, score_threshold: float = 0.6
    ) -> List[str]:
        if max_atoms <= 0:
            return []

        selected_atoms = atoms[:max_atoms]
        sources: List[str] = []
        seen: set[str] = set()
        for atom in selected_atoms:
            try:
                vector = self.embed(atom)
                resp = self._client.post(
                    f"{self._qdrant}/collections/{self._collection}/points/search",
                    json={"vector": vector, "limit": 1, "with_payload": True},
                )
                resp.raise_for_status()
                results = resp.json().get("result", [])
                if not results or results[0].get("score", 0) <= score_threshold:
                    continue
                nl = results[0].get("payload", {}).get("nl")
                if nl and nl not in seen:
                    seen.add(nl)
                    sources.append(nl)
            except Exception as exc:
                logger.debug("Source lookup failed for atom %r: %s", atom, exc)
        return sources

    def close(self):
        self._client.close()
