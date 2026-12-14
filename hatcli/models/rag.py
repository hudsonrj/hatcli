"""RAG leve: chunks + pontuação BM25, sem embeddings e sem rede."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List, Optional

from .. import paths

TEXT_SUFFIXES = {
    ".md", ".txt", ".rst", ".py", ".js", ".ts", ".json", ".yaml", ".yml", ".toml",
    ".html", ".css", ".csv", ".sql", ".sh", ".java", ".go", ".rs", ".c", ".h", ".pdf",
}
STOPWORDS = set(
    "que para com uma dos das por como mais mas foi ser sao esta este essa esse isso nos nas aos "
    "pela pelo sobre entre quando qual quais the and for with that this from are".split()
)


@dataclass
class DocumentChunk:
    id: str
    content: str
    source: str
    chunk_index: int
    metadata: dict = field(default_factory=dict)


def extract_text(path: Path) -> str:
    data = path.read_bytes()
    if data[:5] == b"%PDF-":
        from pypdf import PdfReader

        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if b"\x00" in data[:4096]:
        raise ValueError(f"arquivo binário não suportado: {path.name}")
    return data.decode("utf-8", errors="ignore")


class LightRAG:
    def __init__(self, name: str, chunk_size: int = 180, chunk_overlap: int = 30) -> None:
        self.name = name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.chunks: List[DocumentChunk] = []
        self._terms: list[dict[str, int]] = []
        self._df: dict[str, int] = {}

    def _tokenize(self, text: str) -> list[str]:
        folded = unicodedata.normalize("NFKD", text.lower())
        folded = "".join(c for c in folded if not unicodedata.combining(c))
        return [t for t in re.findall(r"[a-z0-9_]+", folded) if len(t) > 2 and t not in STOPWORDS]

    def _split(self, text: str) -> list[str]:
        words = text.split()
        step = max(1, self.chunk_size - self.chunk_overlap)
        out = []
        for i in range(0, len(words), step):
            out.append(" ".join(words[i : i + self.chunk_size]))
            if i + self.chunk_size >= len(words):
                break
        return out

    def add_document(self, content: str, source: str, doc_id: Optional[str] = None) -> int:
        """Indexa um documento (substitui versão anterior da mesma fonte)."""
        doc_id = doc_id or re.sub(r"\W+", "_", source)
        self.chunks = [c for c in self.chunks if c.source != source]
        parts = self._split(content)
        self.chunks += [
            DocumentChunk(f"{doc_id}_chunk_{i}", text, source, i) for i, text in enumerate(parts)
        ]
        self._rebuild_index()
        return len(parts)

    def add_file(self, path: str) -> int:
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(f"Arquivo não encontrado: {path}")
        return self.add_document(extract_text(p), source=str(p), doc_id=p.stem)

    def add_directory(self, path: str, pattern: str = "*") -> int:
        base = Path(path)
        if not base.is_dir():
            raise FileNotFoundError(f"Diretório não encontrado: {path}")
        total = 0
        for file in sorted(base.rglob(pattern)):
            rel = file.relative_to(base).parts
            if not file.is_file() or any(p.startswith(".") or p == "node_modules" for p in rel):
                continue
            if file.suffix.lower() not in TEXT_SUFFIXES:
                continue
            try:
                total += self.add_file(str(file))
            except Exception as exc:
                print(f"[hatcli] Aviso: '{file}' não indexado: {exc}")
        return total

    def _rebuild_index(self) -> None:
        self._terms, self._df = [], {}
        for chunk in self.chunks:
            freq: dict[str, int] = {}
            for t in self._tokenize(chunk.content):
                freq[t] = freq.get(t, 0) + 1
            self._terms.append(freq)
            for t in freq:
                self._df[t] = self._df.get(t, 0) + 1

    def search(self, query: str, top_k: int = 5) -> List[DocumentChunk]:
        terms = set(self._tokenize(query))
        if not terms or not self.chunks:
            return []
        n = len(self.chunks)
        average = sum(sum(f.values()) for f in self._terms) / n or 1
        scored = []
        for i, freq in enumerate(self._terms):
            length = sum(freq.values())
            score = 0.0
            for t in terms:
                if tf := freq.get(t):
                    idf = math.log(1 + (n - self._df[t] + 0.5) / (self._df[t] + 0.5))
                    score += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * length / average))
            if score > 0:
                scored.append((score, i))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [self.chunks[i] for _, i in scored[:top_k]]

    def get_context(self, query: str, top_k: int = 5, max_chars: int = 6000) -> str:
        parts: list[str] = []
        total = 0
        for chunk in self.search(query, top_k):
            piece = f"\n[Fonte: {chunk.source}]\n{chunk.content}\n"
            room = max_chars - total
            if len(piece) > room:
                if parts:
                    break
                piece = piece[:room]  # nunca devolve vazio por causa de um chunk grande
            parts.append(piece)
            total += len(piece)
        return "\n".join(parts)

    def save(self, path: str | Path) -> None:
        data = {
            "name": self.name,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "chunks": [asdict(c) for c in self.chunks],
        }
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "LightRAG":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        rag = cls(data.get("name", Path(path).stem))
        by_source: dict[str, list[dict]] = {}
        for c in data.get("chunks", []):
            by_source.setdefault(c["source"], []).append(c)
        for source, chunks in by_source.items():
            if any(len(c["content"].split()) > rag.chunk_size for c in chunks):
                # índices antigos (chunks de 500 palavras): refaz no tamanho atual
                words: list[str] = []
                for c in sorted(chunks, key=lambda c: c["chunk_index"]):
                    new = c["content"].split()
                    words += new[data.get("chunk_overlap", 50) :] if words else new
                rag.add_document(" ".join(words), source)
            else:
                rag.chunks += [DocumentChunk(**c) for c in chunks]
        rag._rebuild_index()
        return rag


_rag_instances: dict[str, LightRAG] = {}


def rag_path(model_name: str) -> Path:
    return paths.models_dir() / "rag" / f"{model_name}.json"


def get_rag(model_name: str) -> Optional[LightRAG]:
    """Índice em memória, do usuário ou embutido no pacote."""
    if model_name in _rag_instances:
        return _rag_instances[model_name]
    for file in (rag_path(model_name), paths.BUNDLED_MODELS / "rag" / f"{model_name}.json"):
        if file.is_file():
            _rag_instances[model_name] = LightRAG.load(file)
            return _rag_instances[model_name]
    return None


def set_rag(model_name: str, rag: LightRAG) -> None:
    """Guarda em memória e em disco."""
    _rag_instances[model_name] = rag
    rag.save(rag_path(model_name))


def remove_rag(model_name: str) -> None:
    _rag_instances.pop(model_name, None)
