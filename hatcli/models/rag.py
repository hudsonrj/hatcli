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
    ".html", ".htm", ".css", ".csv", ".sql", ".sh", ".java", ".go", ".rs", ".c", ".h", ".pdf",
    ".docx", ".pptx", ".xlsx", ".eml", ".log", ".ini", ".xml",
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


def _xml_text(raw: bytes, tags: tuple[str, ...]) -> str:
    """Texto dos elementos <w:t>/<a:t>/<t>… de um XML do Office, um parágrafo por linha."""
    import xml.etree.ElementTree as ET

    out: list[str] = []
    for el in ET.fromstring(raw).iter():
        name = el.tag.rsplit("}", 1)[-1]
        if name in tags and el.text:
            out.append(el.text)
        elif name in ("p", "br", "tr", "row") and out and out[-1] != "\n":
            out.append("\n")
    return "".join(out)


def _office_text(path: Path) -> str:
    """docx, pptx e xlsx são zips de XML: lê o texto sem depender de bibliotecas extras."""
    import re as _re
    import zipfile

    suffix = path.suffix.lower()
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if suffix == ".docx":
            return _xml_text(z.read("word/document.xml"), ("t",))
        if suffix == ".pptx":
            slides = sorted((n for n in names if _re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                            key=lambda n: int(_re.findall(r"\d+", n)[0]))
            return "\n\n".join(f"[Slide {i}]\n" + _xml_text(z.read(n), ("t",)) for i, n in enumerate(slides, 1))
        if suffix == ".xlsx":
            import xml.etree.ElementTree as ET

            def text_of(node) -> str:
                return "".join(t.text or "" for t in node.iter() if t.tag.rsplit("}", 1)[-1] == "t")

            shared: list[str] = []
            if "xl/sharedStrings.xml" in names:
                shared = [text_of(si) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
            sheets = sorted(n for n in names if _re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
            parts = []
            for n in sheets:
                rows = []
                for row in ET.fromstring(z.read(n)).iter():
                    if row.tag.rsplit("}", 1)[-1] != "row":
                        continue
                    cells = []
                    for c in row:
                        value = next((v.text for v in c if v.tag.rsplit("}", 1)[-1] == "v"), None) or ""
                        if c.get("t") == "s" and value.isdigit() and int(value) < len(shared):
                            value = shared[int(value)]
                        elif c.get("t") == "inlineStr":
                            value = text_of(c)
                        cells.append(value)
                    rows.append(" | ".join(cells))
                parts.append(f"[Planilha {Path(n).stem}]\n" + "\n".join(rows))
            return "\n\n".join(parts)
    raise ValueError(f"formato do Office não suportado: {path.name}")


def extract_text(path: Path) -> str:
    data = path.read_bytes()
    if data[:5] == b"%PDF-":
        from pypdf import PdfReader

        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if data[:2] == b"PK" and path.suffix.lower() in (".docx", ".pptx", ".xlsx"):
        return _office_text(path)
    if path.suffix.lower() == ".eml":
        from email import policy
        from email.parser import BytesParser

        message = BytesParser(policy=policy.default).parsebytes(data)
        body = message.get_body(preferencelist=("plain", "html"))
        head = f"De: {message['from']}\nPara: {message['to']}\nAssunto: {message['subject']}\nData: {message['date']}\n\n"
        return head + (body.get_content() if body else "")
    if path.suffix.lower() in (".html", ".htm"):
        import html as _html
        import re as _re

        text = data.decode("utf-8", errors="ignore")
        text = _re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
        return _html.unescape(_re.sub(r"(?s)<[^>]+>", " ", text))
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

    def add_document(self, content: str, source: str, doc_id: Optional[str] = None,
                     metadata: Optional[dict] = None, rebuild: bool = True) -> int:
        """Indexa um documento (substitui versão anterior da mesma fonte)."""
        doc_id = doc_id or re.sub(r"\W+", "_", source)
        self.chunks = [c for c in self.chunks if c.source != source]
        parts = self._split(content)
        self.chunks += [
            DocumentChunk(f"{doc_id}_chunk_{i}", text, source, i, dict(metadata or {}))
            for i, text in enumerate(parts)
        ]
        if rebuild:
            self._rebuild_index()
        return len(parts)

    def sync_folders(self, roots: List[Path]) -> dict[str, int]:
        """Deixa o índice igual às pastas: indexa o que é novo ou mudou e esquece o que sumiu.

        Compara tamanho e data de cada arquivo, então rodar de novo sem mudanças não lê nada.
        """
        seen: dict[str, str] = {}
        for base in roots:
            if not base.is_dir():
                continue
            for file in sorted(base.rglob("*")):
                rel = file.relative_to(base).parts
                if not file.is_file() or any(p.startswith(".") or p == "node_modules" for p in rel):
                    continue
                if file.suffix.lower() in TEXT_SUFFIXES:
                    stat = file.stat()
                    seen[str(file)] = f"{stat.st_mtime_ns}:{stat.st_size}"
        known = {c.source: c.metadata.get("sig") for c in self.chunks}
        report = {"novos": 0, "alterados": 0, "removidos": 0, "ignorados": 0, "trechos": 0}
        stale = [src for src in known if src not in seen]
        if stale:
            self.chunks = [c for c in self.chunks if c.source in seen]
            report["removidos"] = len(stale)
        for source, sig in seen.items():
            if known.get(source) == sig:
                continue
            try:
                text = extract_text(Path(source))
            except Exception as exc:
                print(f"[hatcli] Aviso: '{source}' não indexado: {exc}")
                report["ignorados"] += 1
                continue
            report["alterados" if source in known else "novos"] += 1
            report["trechos"] += self.add_document(text, source, doc_id=Path(source).stem,
                                                   metadata={"sig": sig}, rebuild=False)
        if stale or report["novos"] or report["alterados"]:
            self._rebuild_index()
        return report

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

    def coverage(self, query: str) -> tuple[int, int]:
        """(termos da pergunta presentes no melhor trecho, termos da pergunta): mede se os documentos tratam do assunto."""
        terms = {t[:6] for t in self._tokenize(query)}  # radical: "conciliar" ≈ "conciliação"
        if getattr(self, "_stems_for", None) is not self._terms:
            self._stems, self._stems_for = [{t[:6] for t in freq} for freq in self._terms], self._terms
        best = max((len(terms & stems) for stems in self._stems), default=0)
        return best, len(terms)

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
    from .. import org  # especialista da empresa: índice composto das camadas

    if "." in model_name and org.exists() and (layered := org.rag_for(model_name)):
        _rag_instances[model_name] = layered  # type: ignore[assignment]
        return layered  # type: ignore[return-value]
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
