import os
import csv
import logging
from typing import List, Dict, Any, Optional
from pypdf import PdfReader
from docx import Document

logger = logging.getLogger(__name__)

class DocumentService:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> List[Dict[str, Any]]:
        """Extracts text page-by-page from a PDF file."""
        pages = []
        try:
            reader = PdfReader(file_path)
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and text.strip():
                    pages.append({
                        "text": text.strip(),
                        "page_number": i + 1
                    })
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {e}")
            raise ValueError(f"Could not parse PDF file: {e}")
        return pages

    @staticmethod
    def extract_text_from_docx(file_path: str) -> List[Dict[str, Any]]:
        """Extracts text from a DOCX file."""
        try:
            doc = Document(file_path)
            full_text = []
            for para in doc.paragraphs:
                if para.text.strip():
                    full_text.append(para.text.strip())
            
            # Extract from tables as well
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        full_text.append(row_text)
            
            text = "\n".join(full_text)
            return [{"text": text, "page_number": None}]
        except Exception as e:
            logger.error(f"Error reading DOCX {file_path}: {e}")
            raise ValueError(f"Could not parse DOCX file: {e}")

    @staticmethod
    def extract_text_from_csv(file_path: str) -> List[Dict[str, Any]]:
        """Extracts text from a CSV file, formatting rows as sentences."""
        try:
            rows = []
            with open(file_path, mode='r', encoding='utf-8-sig', errors='ignore') as f:
                reader = csv.reader(f)
                headers = next(reader, None)
                for i, row in enumerate(reader):
                    if not any(row):
                        continue
                    if headers:
                        row_str = ", ".join(f"{h}: {val}" for h, val in zip(headers, row) if val.strip())
                    else:
                        row_str = ", ".join(val for val in row if val.strip())
                    if row_str:
                        rows.append(row_str)
            
            text = "\n".join(rows)
            return [{"text": text, "page_number": None}]
        except Exception as e:
            logger.error(f"Error reading CSV {file_path}: {e}")
            raise ValueError(f"Could not parse CSV file: {e}")

    @staticmethod
    def extract_text_from_txt(file_path: str) -> List[Dict[str, Any]]:
        """Extracts text from a TXT or Markdown file."""
        try:
            with open(file_path, mode='r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
            return [{"text": text.strip(), "page_number": None}]
        except Exception as e:
            logger.error(f"Error reading text/markdown {file_path}: {e}")
            raise ValueError(f"Could not parse text/markdown file: {e}")

    def extract_document_content(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        """Detects file type and extracts raw text list with page numbers."""
        ext = os.path.splitext(filename.lower())[1]
        if ext == '.pdf':
            return self.extract_text_from_pdf(file_path)
        elif ext == '.docx':
            return self.extract_text_from_docx(file_path)
        elif ext in ['.csv']:
            return self.extract_text_from_csv(file_path)
        elif ext in ['.txt', '.md', '.markdown']:
            return self.extract_text_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file extension: {ext}")

    def split_into_chunks(self, pages: List[Dict[str, Any]], filename: str, chunk_size: int, chunk_overlap: int) -> List[Dict[str, Any]]:
        """
        Splits extracted text pages into overlapping chunks of character size chunk_size.
        Keeps track of the source filename and page number.
        """
        chunks = []
        for page_data in pages:
            text = page_data["text"]
            page_num = page_data["page_number"]
            
            if len(text) <= chunk_size:
                chunks.append({
                    "text": text,
                    "metadata": {
                        "source": filename,
                        "page": page_num
                    }
                })
                continue
                
            start = 0
            while start < len(text):
                end = start + chunk_size
                # If we are not at the end of the text, try to find a natural boundary
                if end < len(text):
                    # Look for paragraph or sentence boundary in the last 15% of the chunk
                    boundary_search_start = max(start, end - int(chunk_size * 0.15))
                    boundary = text.rfind('\n', boundary_search_start, end)
                    if boundary == -1:
                        boundary = text.rfind('. ', boundary_search_start, end)
                    if boundary != -1:
                        end = boundary + 1
                
                chunk_text = text[start:end].strip()
                if chunk_text:
                    chunks.append({
                        "text": chunk_text,
                        "metadata": {
                            "source": filename,
                            "page": page_num
                        }
                    })
                
                start = end - chunk_overlap
                if start >= len(text) or (end - start) <= 0:
                    break
                    
        return chunks
