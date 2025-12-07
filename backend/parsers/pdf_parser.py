"""PDF parser using PyMuPDF."""

import re
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF
import structlog

log = structlog.get_logger()


@dataclass
class ParsedDocument:
    """Result of PDF parsing."""

    doc_id: str
    filename: str
    titulo: str
    tipo: str  # LEI, DECRETO, INSTRUCAO_NORMATIVA, PORTARIA, PARECER
    numero: str
    data: str
    orgao: str
    texto_completo: str
    paginas: int
    metadata: dict = field(default_factory=dict)


class PDFParser:
    """Parse PDF documents and extract text + metadata."""

    # Patterns para identificar tipo de documento
    TIPO_PATTERNS = {
        "LEI": r"LEI\s+(?:Nº|N[°º]?|FEDERAL)?\s*[\d\.]+",
        "DECRETO": r"DECRETO\s+(?:Nº|N[°º]?)?\s*[\d\.]+",
        "INSTRUCAO_NORMATIVA": r"INSTRU[CÇ][AÃ]O\s+NORMATIVA",
        "PORTARIA": r"PORTARIA\s+(?:CGE\s+)?(?:Nº|N[°º]?)?\s*[\d]+",
        "PARECER": r"PARECER\s+(?:REFERENCIAL\s+)?(?:CGE\s+)?(?:Nº|N[°º]?)?\s*[\d]+",
    }

    def parse(self, file_path: Path | str) -> ParsedDocument:
        """
        Parse PDF and extract text + metadata.

        Args:
            file_path: Path to PDF file

        Returns:
            ParsedDocument with extracted content
        """
        file_path = Path(file_path)
        log.info("parsing_pdf", file=file_path.name)

        doc = fitz.open(file_path)

        # Extrair texto de todas as páginas
        texto_paginas = []
        for page in doc:
            texto_paginas.append(page.get_text())

        texto_completo = "\n\n".join(texto_paginas)

        # Identificar tipo e metadata
        tipo = self._detect_tipo(texto_completo)
        numero = self._extract_numero(texto_completo, tipo)
        data = self._extract_data(texto_completo)
        titulo = self._extract_titulo(texto_completo, tipo, numero)

        doc_id = f"{tipo}-{numero}".replace("/", "-").replace(" ", "_")

        log.info(
            "pdf_parsed",
            doc_id=doc_id,
            tipo=tipo,
            numero=numero,
            paginas=len(doc),
        )

        return ParsedDocument(
            doc_id=doc_id,
            filename=file_path.name,
            titulo=titulo,
            tipo=tipo,
            numero=numero,
            data=data,
            orgao="CGE-PI",
            texto_completo=texto_completo,
            paginas=len(doc),
            metadata={
                "file_path": str(file_path),
                "file_size": file_path.stat().st_size,
            },
        )

    def _detect_tipo(self, texto: str) -> str:
        """Detect document type from text."""
        texto_inicio = texto[:2000].upper()

        for tipo, pattern in self.TIPO_PATTERNS.items():
            if re.search(pattern, texto_inicio, re.IGNORECASE):
                return tipo

        return "DOCUMENTO"

    def _extract_numero(self, texto: str, tipo: str) -> str:
        """Extract document number."""
        texto_inicio = texto[:2000]

        patterns = {
            "LEI": r"LEI\s+(?:Nº|N[°º]?|FEDERAL)?\s*([\d\.]+(?:/\d+)?)",
            "DECRETO": r"DECRETO\s+(?:Nº|N[°º]?)?\s*([\d\.]+(?:/\d+)?)",
            "INSTRUCAO_NORMATIVA": r"INSTRU[CÇ][AÃ]O\s+NORMATIVA\s+(?:Nº|N[°º]?)?\s*([\d]+(?:/\d+)?)",
            "PORTARIA": r"PORTARIA\s+(?:CGE\s+)?(?:Nº|N[°º]?)?\s*([\d]+(?:/\d+)?)",
            "PARECER": r"PARECER\s+(?:REFERENCIAL\s+)?(?:CGE\s+)?(?:Nº|N[°º]?)?\s*([\d]+(?:-\d+)?(?:/\d+)?)",
        }

        pattern = patterns.get(tipo, r"(?:Nº|N[°º]?)\s*([\d\.]+(?:/\d+)?)")
        match = re.search(pattern, texto_inicio, re.IGNORECASE)

        if match:
            return match.group(1)

        return "SN"  # Sem número

    def _extract_data(self, texto: str) -> str:
        """Extract document date."""
        texto_inicio = texto[:3000]

        # Pattern para datas em português
        pattern = r"(\d{1,2})\s+de\s+(janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\s+de\s+(\d{4})"
        match = re.search(pattern, texto_inicio, re.IGNORECASE)

        if match:
            dia, mes, ano = match.groups()
            meses = {
                "janeiro": "01", "fevereiro": "02", "março": "03", "marco": "03",
                "abril": "04", "maio": "05", "junho": "06", "julho": "07",
                "agosto": "08", "setembro": "09", "outubro": "10",
                "novembro": "11", "dezembro": "12",
            }
            mes_num = meses.get(mes.lower(), "01")
            return f"{ano}-{mes_num}-{int(dia):02d}"

        return "DATA_NAO_ENCONTRADA"

    def _extract_titulo(self, texto: str, tipo: str, numero: str) -> str:
        """Extract or generate document title."""
        # Tentar extrair ementa
        match = re.search(
            r"(?:EMENTA|Dispõe\s+sobre|Regulamenta|Estabelece|Institui)[:\s]+(.+?)(?:\n\n|\.\s+Art)",
            texto[:3000],
            re.IGNORECASE | re.DOTALL,
        )

        if match:
            ementa = match.group(1).strip()
            # Limitar tamanho
            if len(ementa) > 200:
                ementa = ementa[:200] + "..."
            return ementa

        return f"{tipo} {numero}"
