# tests/unit/test_document_processor.py
from unittest.mock import patch, MagicMock
from app.services.document_processor import DocumentProcessor


def test_extract_text_from_pdf_bytes():
    processor = DocumentProcessor()
    with patch("app.services.document_processor.PdfReader") as mock_pdf:
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Sales support billing IVR requirements"
        mock_pdf.return_value.pages = [mock_page]
        result = processor.extract_from_bytes(b"%PDF-1.4 fake", "application/pdf")
    assert "Sales" in result
    assert "IVR" in result


def test_extract_text_from_plain_text():
    processor = DocumentProcessor()
    text = b"Build an IVR for our healthcare company"
    result = processor.extract_from_bytes(text, "text/plain")
    assert "IVR" in result


def test_extract_text_from_docx():
    processor = DocumentProcessor()
    with patch("app.services.document_processor.Document") as mock_doc:
        para1 = MagicMock()
        para1.text = "Sales IVR workflow requirements"
        para2 = MagicMock()
        para2.text = "   "  # whitespace-only — should be excluded
        para3 = MagicMock()
        para3.text = "Billing support flows"
        mock_doc.return_value.paragraphs = [para1, para2, para3]
        result = processor.extract_from_bytes(b"fake docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    assert "Sales IVR workflow requirements" in result
    assert "Billing support flows" in result
    assert "   " not in result  # whitespace-only paragraphs filtered
