import io

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover
    PdfReader = None  # type: ignore[assignment,misc]

try:
    from docx import Document
except ImportError:  # pragma: no cover
    Document = None  # type: ignore[assignment,misc]


class DocumentProcessor:
    def extract_from_bytes(self, content: bytes, content_type: str) -> str:
        if content_type == "application/pdf":
            return self._extract_pdf(content)
        elif content_type in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword",
        ):
            return self._extract_docx(content)
        else:
            return content.decode("utf-8", errors="replace")

    def _extract_pdf(self, content: bytes) -> str:
        if PdfReader is None:
            raise ImportError("pypdf is required for PDF extraction: pip install pypdf")
        reader = PdfReader(io.BytesIO(content))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text and text.strip():
                pages.append(text)
        return "\n\n".join(pages)

    def _extract_docx(self, content: bytes) -> str:
        if Document is None:
            raise ImportError("python-docx is required for DOCX extraction: pip install python-docx")
        doc = Document(io.BytesIO(content))
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())

    async def get_extracted_text(self, document_id: str) -> str:
        """Fetch pre-extracted text from DB. Stub for now."""
        # In production: query source_documents table via injected AsyncSession
        return ""
