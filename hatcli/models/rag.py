"""Sistema RAG (Retrieval-Augmented Generation) leve para modelos customizados.

Indexa documentos em chunks e busca os mais relevantes para injetar
no contexto antes de gerar a resposta. Não depende de embeddings externos —
usa similaridade simples por sobreposição de termos, funcionando offline.
"""

from __future__ import annotations

import re
import os
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class DocumentChunk:
    """Um pedaço de documento indexado."""
    id: str
    content: str
    source: str
    chunk_index: int
    metadata: dict = field(default_factory=dict)


class LightRAG:
    """RAG leve: indexa documentos e busca chunks relevantes por similaridade de texto."""

    def __init__(self, name: str, chunk_size: int = 500, chunk_overlap: int = 50) -> None:
        self.name = name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.chunks: List[DocumentChunk] = []
        self._term_index: dict[str, list[int]] = {}  # termo -> indices de chunks
        self._chunk_terms: list[dict[str, int]] = []  # indice -> {termo: frequencia}

    # ------------------------------------------------------------------ #
    def _tokenize(self, text: str) -> list[str]:
        """Divide texto em termos (palavras) normalizados."""
        text = text.lower()
        text = re.sub(r"[^\w\sà-ÿ]", " ", text)  # mantém letras acentuadas
        return [t for t in text.split() if len(t) > 2]

    def _chunk_text(self, text: str, source: str, doc_id: str) -> List[DocumentChunk]:
        """Divide um texto em chunks com sobreposição."""
        words = text.split()
        chunks = []
        i = 0
        chunk_index = 0
        while i < len(words):
            chunk_words = words[i : i + self.chunk_size]
            chunk_text = " ".join(chunk_words)
            chunks.append(
                DocumentChunk(
                    id=f"{doc_id}_chunk_{chunk_index}",
                    content=chunk_text,
                    source=source,
                    chunk_index=chunk_index,
                )
            )
            chunk_index += 1
            i += self.chunk_size - self.chunk_overlap
            if i >= len(words):
                break
        return chunks

    # ------------------------------------------------------------------ #
    def add_document(self, content: str, source: str, doc_id: Optional[str] = None) -> int:
        """Adiciona um documento ao índice RAG. Retorna o número de chunks criados."""
        if doc_id is None:
            doc_id = source.replace("/", "_").replace(" ", "_")
        novos_chunks = self._chunk_text(content, source, doc_id)
        start_index = len(self.chunks)
        for idx, chunk in enumerate(novos_chunks):
            chunk.id = f"{doc_id}_chunk_{start_index + idx}"
            self.chunks.append(chunk)
        self._rebuild_index()
        return len(novos_chunks)

    def add_file(self, path: str) -> int:
        """Adiciona um arquivo de texto ao índice RAG."""
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {path}")
        content = p.read_text(encoding="utf-8", errors="ignore")
        return self.add_document(content, source=str(p), doc_id=p.stem)

    def add_directory(self, path: str, pattern: str = "*") -> int:
        """Adiciona todos os arquivos de um diretório correspondentes ao padrão."""
        total = 0
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Diretório não encontrado: {path}")
        for arquivo in p.rglob(pattern):
            if arquivo.is_file():
                try:
                    total += self.add_file(str(arquivo))
                except Exception:  # pragma: no cover
                    continue
        return total

    def _rebuild_index(self) -> None:
        """Reconstrói o índice de termos invertido."""
        self._term_index = {}
        self._chunk_terms = []
        for i, chunk in enumerate(self.chunks):
            termos = self._tokenize(chunk.content)
            freq: dict[str, int] = {}
            for t in termos:
                freq[t] = freq.get(t, 0) + 1
            self._chunk_terms.append(freq)
            for t in freq:
                self._term_index.setdefault(t, []).append(i)

    # ------------------------------------------------------------------ #
    def _score_chunk(self, query_terms: list[str], chunk_index: int) -> float:
        """Calcula similaridade simples entre consulta e chunk (overlap de termos)."""
        if not self._chunk_terms:
            return 0.0
        chunk_freq = self._chunk_terms[chunk_index]
        if not chunk_freq:
            return 0.0
        total_terms = sum(chunk_freq.values())
        if total_terms == 0:
            return 0.0

        score = 0.0
        for termo in query_terms:
            if termo in chunk_freq:
                # TF simples normalizado
                tf = chunk_freq[termo] / total_terms
                # IDF aproximado: termos raros valem mais
                idf = math.log(len(self.chunks) / (1 + len(self._term_index.get(termo, []))))
                score += tf * idf
        return score

    def search(self, query: str, top_k: int = 5) -> List[DocumentChunk]:
        """Busca os top_k chunks mais relevantes para a consulta."""
        if not self.chunks:
            return []

        query_terms = self._tokenize(query)
        if not query_terms:
            return []

        # Candidatos: chunks que compartilham pelo menos um termo com a consulta
        candidate_indices = set()
        for termo in query_terms:
            for idx in self._term_index.get(termo, []):
                candidate_indices.add(idx)

        if not candidate_indices:
            return []

        scored = [
            (idx, self._score_chunk(query_terms, idx)) for idx in candidate_indices
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        top = [idx for idx, _ in scored[:top_k] if _ > 0]
        return [self.chunks[idx] for idx in top]

    def get_context(self, query: str, top_k: int = 5, max_chars: int = 3000) -> str:
        """Retorna o contexto dos chunks mais relevantes como texto formatado."""
        results = self.search(query, top_k=top_k)
        if not results:
            return ""

        partes = []
        total = 0
        for chunk in results:
            trecho = f"\n[Fonte: {chunk.source}]\n{chunk.content}\n"
            if total + len(trecho) > max_chars:
                break
            partes.append(trecho)
            total += len(trecho)

        return "\n".join(partes)

    def save(self, path: str) -> None:
        """Salva o índice RAG em arquivo JSON."""
        import json

        dados = {
            "name": self.name,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "chunks": [
                {
                    "id": c.id,
                    "content": c.content,
                    "source": c.source,
                    "chunk_index": c.chunk_index,
                    "metadata": c.metadata,
                }
                for c in self.chunks
            ],
        }
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str) -> "LightRAG":
        """Carrega um índice RAG salvo."""
        import json

        dados = json.loads(Path(path).read_text(encoding="utf-8"))
        rag = cls(
            name=dados.get("name", Path(path).stem),
            chunk_size=dados.get("chunk_size", 500),
            chunk_overlap=dados.get("chunk_overlap", 50),
        )
        for c in dados.get("chunks", []):
            chunk = DocumentChunk(
                id=c["id"],
                content=c["content"],
                source=c["source"],
                chunk_index=c["chunk_index"],
                metadata=c.get("metadata", {}),
            )
            rag.chunks.append(chunk)
        rag._rebuild_index()
        return rag


# Instâncias globais por nome de modelo
_rag_instances: dict[str, LightRAG] = {}


def get_rag(model_name: str) -> Optional[LightRAG]:
    return _rag_instances.get(model_name)


def set_rag(model_name: str, rag: LightRAG) -> None:
    _rag_instances[model_name] = rag


def remove_rag(model_name: str) -> None:
    _rag_instances.pop(model_name, None)
