"""JSON-backed storage for the campaign app."""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any


class CampaignStore:
    def __init__(self, data_dir: Path | str):
        self.data_dir = Path(data_dir)
        self.campaigns_path = self.data_dir / "campaigns.json"
        self._lock = threading.Lock()

    def list_campaigns(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._read_all()

    def get_campaign(self, campaign_id: str) -> dict[str, Any]:
        for campaign in self.list_campaigns():
            if campaign["id"] == campaign_id:
                return campaign
        raise KeyError(campaign_id)

    def save_campaign(self, campaign: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            campaigns = [c for c in self._read_all() if c["id"] != campaign["id"]]
            campaigns.insert(0, campaign)
            self._write_all(campaigns)
        return campaign

    def _read_all(self) -> list[dict[str, Any]]:
        if not self.campaigns_path.exists():
            return []
        with self.campaigns_path.open() as f:
            return json.load(f)

    def _write_all(self, campaigns: list[dict[str, Any]]) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=self.data_dir, suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(campaigns, f, indent=2)
            os.replace(tmp_path, self.campaigns_path)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)


class BrandSourceStore:
    """Stores raw brand inputs and normalized text for lightweight retrieval."""

    def __init__(self, data_dir: Path | str):
        self.data_dir = Path(data_dir)
        self.sources_dir = self.data_dir / "brand_sources"
        self.docs_dir = self.data_dir / "brand_docs"

    def list_sources(self) -> list[dict[str, Any]]:
        self.sources_dir.mkdir(parents=True, exist_ok=True)
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        sources = []
        for path in sorted(self.sources_dir.iterdir(), key=lambda item: item.stat().st_mtime, reverse=True):
            if not path.is_file():
                continue
            doc_path = self.docs_dir / f"{path.stem}.md"
            sources.append(
                {
                    "id": path.stem,
                    "filename": path.name,
                    "source_path": str(path.relative_to(self.data_dir)),
                    "normalized_doc": str(doc_path.relative_to(self.data_dir)) if doc_path.exists() else "",
                    "kind": "pdf" if path.suffix.lower() == ".pdf" else "text",
                    "status": "pdf_saved_extraction_pending"
                    if path.suffix.lower() == ".pdf"
                    else "ready_for_rag",
                    "bytes": path.stat().st_size,
                }
            )
        return sources

    def save_text(self, title: str, text: str) -> dict[str, Any]:
        clean_text = text.strip()
        if not clean_text:
            raise ValueError("Text source cannot be empty")

        stem = self._unique_stem(title or "brand-notes")
        source_path = self.sources_dir / f"{stem}.txt"
        doc_path = self.docs_dir / f"{stem}.md"
        self.sources_dir.mkdir(parents=True, exist_ok=True)
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        source_path.write_text(clean_text)
        doc_path.write_text(self._to_markdown(title or "Brand notes", clean_text))
        return self._source_record(source_path, doc_path, "ready_for_rag")

    def save_file(self, filename: str, content_type: str, data: bytes) -> dict[str, Any]:
        if not data:
            raise ValueError("Uploaded file cannot be empty")

        suffix = Path(filename).suffix.lower()
        if suffix not in {".pdf", ".txt", ".md"}:
            raise ValueError("Upload a PDF, TXT, or MD file")

        stem = self._unique_stem(Path(filename).stem or "brand-source")
        source_path = self.sources_dir / f"{stem}{suffix}"
        doc_path = self.docs_dir / f"{stem}.md"
        self.sources_dir.mkdir(parents=True, exist_ok=True)
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        source_path.write_bytes(data)

        if suffix == ".pdf":
            extracted_text = self._extract_pdf_text(source_path)
            if extracted_text.strip():
                doc_path.write_text(self._to_markdown(Path(filename).name, extracted_text))
                return self._source_record(source_path, doc_path, "ready_for_rag")
            doc_path.write_text(
                self._to_markdown(
                    Path(filename).name,
                    "PDF saved, but no extractable text was found. If this is a scanned PDF, "
                    "run OCR or paste the brand text into Brand Intake.",
                )
            )
            return self._source_record(source_path, doc_path, "pdf_no_extractable_text")

        text = data.decode("utf-8", errors="replace").strip()
        doc_path.write_text(self._to_markdown(Path(filename).stem, text))
        return self._source_record(source_path, doc_path, "ready_for_rag")

    def _source_record(self, source_path: Path, doc_path: Path, status: str) -> dict[str, Any]:
        return {
            "id": source_path.stem,
            "filename": source_path.name,
            "source_path": str(source_path.relative_to(self.data_dir)),
            "normalized_doc": str(doc_path.relative_to(self.data_dir)),
            "kind": "pdf" if source_path.suffix.lower() == ".pdf" else "text",
            "status": status,
            "bytes": source_path.stat().st_size,
        }

    def _unique_stem(self, name: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower() or "brand-source"
        return f"{slug}-{uuid.uuid4().hex[:8]}"

    def combined_docs_text(self, limit_chars: int = 30000) -> str:
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        chunks = []
        total = 0
        for path in sorted(self.docs_dir.glob("*.md")):
            text = path.read_text()
            if not text.strip():
                continue
            remaining = limit_chars - total
            if remaining <= 0:
                break
            excerpt = text[:remaining]
            chunks.append(f"## Source: {path.name}\n\n{excerpt}")
            total += len(excerpt)
        return "\n\n".join(chunks)

    @staticmethod
    def _extract_pdf_text(path: Path) -> str:
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            pages = [page.extract_text() or "" for page in reader.pages]
        except Exception:
            return ""
        return "\n\n".join(page.strip() for page in pages if page.strip())

    @staticmethod
    def _to_markdown(title: str, text: str) -> str:
        heading = title.strip() or "Brand source"
        return f"# {heading}\n\n{text.strip()}\n"
