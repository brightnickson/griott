"""
PDF Text Extractor
"""
import fitz  # PyMuPDF
from typing import Optional
import io


class PDFExtractor:
    """Extract text from PDF documents"""
    
    @staticmethod
    def extract_text(pdf_bytes: bytes) -> str:
        """
        Extract text from PDF bytes
        
        Args:
            pdf_bytes: PDF content as bytes
            
        Returns:
            Extracted text
        """
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            text = ""
            
            for page in doc:
                text += page.get_text()
            
            doc.close()
            
            # Clean up text
            text = text.strip()
            # Remove excessive whitespace
            import re
            text = re.sub(r'\s+', ' ', text)
            
            return text
        except Exception as e:
            raise Exception(f"PDF extraction failed: {str(e)}")
    
    @staticmethod
    def extract_text_from_file(file_path: str) -> str:
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text
        """
        try:
            doc = fitz.open(file_path)
            text = ""
            
            for page in doc:
                text += page.get_text()
            
            doc.close()
            
            # Clean up text
            text = text.strip()
            import re
            text = re.sub(r'\s+', ' ', text)
            
            return text
        except Exception as e:
            raise Exception(f"PDF extraction failed: {str(e)}")
    
    @staticmethod
    def extract_metadata(pdf_bytes: bytes) -> dict:
        """
        Extract metadata from PDF
        
        Args:
            pdf_bytes: PDF content as bytes
            
        Returns:
            Dictionary with PDF metadata
        """
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            metadata = {
                "title": doc.metadata.get("title"),
                "author": doc.metadata.get("author"),
                "subject": doc.metadata.get("subject"),
                "keywords": doc.metadata.get("keywords"),
                "creator": doc.metadata.get("creator"),
                "producer": doc.metadata.get("producer"),
                "page_count": len(doc),
            }
            doc.close()
            return metadata
        except Exception as e:
            return {}
    
    @staticmethod
    def extract_emails(text: str) -> list:
        """Extract email addresses from PDF text"""
        import re
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = re.findall(email_pattern, text)
        return list(set(emails))
    
    @staticmethod
    def extract_phone_numbers(text: str) -> list:
        """Extract phone numbers from PDF text"""
        import re
        phone_patterns = [
            r'\+?[\d\s-]{10,}',
            r'\(\d{3}\)[\s-]?\d{3}[\s-]?\d{4}',
            r'\d{3}[\s-]?\d{3}[\s-]?\d{4}',
        ]
        
        phones = []
        for pattern in phone_patterns:
            phones.extend(re.findall(pattern, text))
        
        return list(set(phones))
