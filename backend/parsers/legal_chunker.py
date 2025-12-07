"""Legal document chunker preserving hierarchy."""

import re
from dataclasses import dataclass, field
from uuid import uuid4

import structlog

from ..config import settings
from .pdf_parser import ParsedDocument

log = structlog.get_logger()


@dataclass
class LegalChunk:
    """Chunk of legal document with hierarchy."""

    chunk_id: str
    doc_id: str
    texto: str
    tipo: str  # capitulo, secao, artigo, paragrafo, inciso, anexo
    hierarquia: list[str] = field(default_factory=list)
    posicao: int = 0
    metadata: dict = field(default_factory=dict)

    def to_payload(self) -> dict:
        """Convert to Qdrant payload."""
        return {
            "chunk_id": self.chunk_id,
            "doc_id": self.doc_id,
            "texto": self.texto,
            "tipo": self.tipo,
            "hierarquia": self.hierarquia,
            "posicao": self.posicao,
            **self.metadata,
        }


class LegalChunker:
    """
    Split legal documents preserving hierarchical structure.

    Recognizes:
    - CAPÍTULO I, II, III...
    - Seção I, II...
    - Art. 1º, 2º...
    - § 1º, 2º...
    - I, II, III (incisos)
    - a), b), c) (alíneas)
    - ANEXO I, II...
    """

    PATTERNS = {
        "capitulo": r"^CAP[ÍI]TULO\s+([IVXLCDM]+)",
        "secao": r"^Se[çc][aã]o\s+([IVXLCDM]+)",
        "artigo": r"^Art\.?\s*(\d+)[º°]?\.?",
        "paragrafo": r"^[§$]\s*(\d+)[º°]?\.?",
        "paragrafo_unico": r"^Par[áa]grafo\s+[úu]nico\.?",
        "inciso": r"^([IVXLCDM]+)\s*[-–]",
        "alinea": r"^([a-z])\)",
        "anexo": r"^ANEXO\s+([IVXLCDM]+|[A-Z])",
    }

    def __init__(
        self,
        max_chunk_size: int = settings.MAX_CHUNK_SIZE,
        overlap: int = settings.CHUNK_OVERLAP,
    ):
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap

    def chunk(self, document: ParsedDocument) -> list[LegalChunk]:
        """
        Split document into chunks preserving legal structure.

        Args:
            document: Parsed document

        Returns:
            List of chunks with hierarchy
        """
        chunks = []
        current_hierarchy = []
        current_text = ""
        current_tipo = "texto"
        position = 0

        lines = document.texto_completo.split("\n")

        for line in lines:
            line_stripped = line.strip()

            if not line_stripped:
                current_text += "\n"
                continue

            # Detectar mudança de seção
            section_type, section_id = self._detect_section(line_stripped)

            if section_type:
                # Salvar chunk anterior se existir
                if current_text.strip():
                    chunks.append(
                        self._create_chunk(
                            doc_id=document.doc_id,
                            texto=current_text.strip(),
                            tipo=current_tipo,
                            hierarquia=current_hierarchy.copy(),
                            posicao=position,
                            metadata={
                                "doc_tipo": document.tipo,
                                "doc_numero": document.numero,
                                "doc_titulo": document.titulo,
                            },
                        )
                    )
                    position += 1

                # Atualizar hierarquia
                current_hierarchy = self._update_hierarchy(
                    current_hierarchy, section_type, section_id
                )
                current_tipo = section_type
                current_text = line + "\n"

            else:
                current_text += line + "\n"

                # Verificar tamanho máximo
                if len(current_text) > self.max_chunk_size:
                    chunks.append(
                        self._create_chunk(
                            doc_id=document.doc_id,
                            texto=current_text.strip(),
                            tipo=current_tipo,
                            hierarquia=current_hierarchy.copy(),
                            posicao=position,
                            metadata={
                                "doc_tipo": document.tipo,
                                "doc_numero": document.numero,
                                "doc_titulo": document.titulo,
                            },
                        )
                    )
                    position += 1

                    # Overlap: manter últimas linhas
                    overlap_text = self._get_overlap(current_text)
                    current_text = overlap_text

        # Último chunk
        if current_text.strip():
            chunks.append(
                self._create_chunk(
                    doc_id=document.doc_id,
                    texto=current_text.strip(),
                    tipo=current_tipo,
                    hierarquia=current_hierarchy.copy(),
                    posicao=position,
                    metadata={
                        "doc_tipo": document.tipo,
                        "doc_numero": document.numero,
                        "doc_titulo": document.titulo,
                    },
                )
            )

        log.info(
            "document_chunked",
            doc_id=document.doc_id,
            chunks=len(chunks),
        )

        return chunks

    def _detect_section(self, line: str) -> tuple[str | None, str | None]:
        """Detect section type and ID from line."""
        for section_type, pattern in self.PATTERNS.items():
            match = re.match(pattern, line, re.IGNORECASE)
            if match:
                section_id = match.group(1) if match.groups() else ""
                return section_type, section_id

        return None, None

    def _update_hierarchy(
        self,
        current: list[str],
        section_type: str,
        section_id: str,
    ) -> list[str]:
        """Update hierarchy based on new section."""
        # Ordem hierárquica
        order = ["capitulo", "secao", "artigo", "paragrafo", "inciso", "alinea", "anexo"]

        try:
            new_level = order.index(section_type)
        except ValueError:
            new_level = len(order)

        # Truncar hierarquia no nível apropriado
        new_hierarchy = []
        for item in current:
            item_type = item.split(":")[0].lower() if ":" in item else ""
            try:
                item_level = order.index(item_type)
                if item_level < new_level:
                    new_hierarchy.append(item)
            except ValueError:
                pass

        # Adicionar nova seção
        new_hierarchy.append(f"{section_type}:{section_id}")

        return new_hierarchy

    def _create_chunk(
        self,
        doc_id: str,
        texto: str,
        tipo: str,
        hierarquia: list[str],
        posicao: int,
        metadata: dict,
    ) -> LegalChunk:
        """Create a new chunk."""
        # Qdrant requires UUID or int for point ID
        chunk_id = str(uuid4())

        return LegalChunk(
            chunk_id=chunk_id,
            doc_id=doc_id,
            texto=texto,
            tipo=tipo,
            hierarquia=hierarquia,
            posicao=posicao,
            metadata=metadata,
        )

    def _get_overlap(self, text: str) -> str:
        """Get overlap text from end of current chunk."""
        lines = text.strip().split("\n")
        overlap_lines = []
        char_count = 0

        for line in reversed(lines):
            if char_count + len(line) > self.overlap:
                break
            overlap_lines.insert(0, line)
            char_count += len(line)

        return "\n".join(overlap_lines) + "\n"
