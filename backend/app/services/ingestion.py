import os
import fitz  # PyMuPDF
import pdfplumber
from pptx import Presentation
import openpyxl
from PIL import Image
import numpy as np
from typing import List, Dict, Any, Optional
import json
import tempfile

try:
    import paddleocr
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

try:
    import faster_whisper
    import ffmpeg
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False

class DocumentChunk:
    """Represents a chunk of text with metadata."""
    
    def __init__(self, doc_id: str, text: str, metadata: Dict[str, Any]):
        self.doc_id = doc_id
        self.text = text
        self.metadata = metadata
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "doc_id": self.doc_id,
            "text": self.text,
            "metadata": self.metadata
        }

class IngestionService:
    """Handles ingestion of various file types."""
    
    def __init__(self):
        self.ocr = None
        if OCR_AVAILABLE:
            try:
                self.ocr = paddleocr.PaddleOCR(use_angle_cls=True, lang='en')
            except Exception as e:
                print(f"OCR initialization failed: {e}")
                self.ocr = None
        
        self.whisper_model = None
        if AUDIO_AVAILABLE:
            try:
                self.whisper_model = faster_whisper.WhisperModel("base", device="cpu")
            except Exception as e:
                print(f"Whisper initialization failed: {e}")
                self.whisper_model = None
    
    def ingest_file(self, file_path: str, file_id: str, filename: str, file_type: str) -> List[DocumentChunk]:
        """
        Ingest a file and return chunks.
        
        Args:
            file_path: Path to the file
            file_id: Unique file identifier
            filename: Original filename
            file_type: Type of file (pdf, pptx, excel, etc.)
            
        Returns:
            List of DocumentChunk objects
        """
        try:
            if file_type == 'pdf':
                return self._ingest_pdf(file_path, file_id, filename)
            elif file_type == 'pptx':
                return self._ingest_pptx(file_path, file_id, filename)
            elif file_type == 'excel':
                return self._ingest_excel(file_path, file_id, filename)
            elif file_type == 'image':
                return self._ingest_image(file_path, file_id, filename)
            elif file_type in ['audio', 'video']:
                return self._ingest_audio_video(file_path, file_id, filename, file_type)
            elif file_type == 'text':
                return self._ingest_text(file_path, file_id, filename)
            elif file_type == 'docx':
                return self._ingest_docx(file_path, file_id, filename)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
        except Exception as e:
            print(f"Error ingesting file {filename}: {e}")
            return []
    
    def _ingest_pdf(self, file_path: str, file_id: str, filename: str) -> List[DocumentChunk]:
        """Extract text from PDF files."""
        chunks = []
        
        try:
            # Use PyMuPDF for text extraction
            doc = fitz.open(file_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                
                if text.strip():
                    chunk = DocumentChunk(
                        doc_id=file_id,
                        text=text.strip(),
                        metadata={
                            "type": "pdf",
                            "page": page_num + 1,
                            "filename": filename,
                            "source_path": file_path
                        }
                    )
                    chunks.append(chunk)
            
            doc.close()
            
        except Exception as e:
            print(f"Error processing PDF {filename}: {e}")
            # Fallback to pdfplumber
            try:
                with pdfplumber.open(file_path) as pdf:
                    for page_num, page in enumerate(pdf.pages):
                        text = page.extract_text()
                        if text and text.strip():
                            chunk = DocumentChunk(
                                doc_id=file_id,
                                text=text.strip(),
                                metadata={
                                    "type": "pdf",
                                    "page": page_num + 1,
                                    "filename": filename,
                                    "source_path": file_path
                                }
                            )
                            chunks.append(chunk)
            except Exception as e2:
                print(f"Fallback PDF processing also failed: {e2}")
        
        return chunks
    
    def _ingest_pptx(self, file_path: str, file_id: str, filename: str) -> List[DocumentChunk]:
        """Extract text from PowerPoint files."""
        chunks = []
        
        try:
            prs = Presentation(file_path)
            
            for slide_num, slide in enumerate(prs.slides):
                slide_text = []
                
                # Extract text from shapes
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text.strip())
                
                if slide_text:
                    combined_text = "\n".join(slide_text)
                    chunk = DocumentChunk(
                        doc_id=file_id,
                        text=combined_text,
                        metadata={
                            "type": "pptx",
                            "slide": slide_num + 1,
                            "filename": filename,
                            "source_path": file_path
                        }
                    )
                    chunks.append(chunk)
        
        except Exception as e:
            print(f"Error processing PPTX {filename}: {e}")
        
        return chunks
    
    def _ingest_excel(self, file_path: str, file_id: str, filename: str) -> List[DocumentChunk]:
        """Extract text from Excel files."""
        chunks = []
        
        try:
            workbook = openpyxl.load_workbook(file_path, data_only=True)
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                sheet_data = []
                
                # Get headers from first row
                headers = []
                for col in range(1, sheet.max_column + 1):
                    cell_value = sheet.cell(row=1, column=col).value
                    headers.append(str(cell_value) if cell_value is not None else f"Column{col}")
                
                # Get data rows
                for row in range(2, min(sheet.max_row + 1, 1000)):  # Limit to 1000 rows
                    row_data = []
                    has_data = False
                    
                    for col in range(1, len(headers) + 1):
                        cell_value = sheet.cell(row=row, column=col).value
                        if cell_value is not None:
                            has_data = True
                            row_data.append(str(cell_value))
                        else:
                            row_data.append("")
                    
                    if has_data:
                        # Create a readable text representation
                        row_text = []
                        for header, value in zip(headers, row_data):
                            if value.strip():
                                row_text.append(f"{header}: {value}")
                        
                        if row_text:
                            sheet_data.append("; ".join(row_text))
                
                if sheet_data:
                    combined_text = "\n".join(sheet_data)
                    chunk = DocumentChunk(
                        doc_id=file_id,
                        text=combined_text,
                        metadata={
                            "type": "excel",
                            "sheet": sheet_name,
                            "filename": filename,
                            "source_path": file_path
                        }
                    )
                    chunks.append(chunk)
            
            workbook.close()
        
        except Exception as e:
            print(f"Error processing Excel {filename}: {e}")
        
        return chunks
    
    def _ingest_image(self, file_path: str, file_id: str, filename: str) -> List[DocumentChunk]:
        """Extract text from images using OCR."""
        chunks = []
        
        if not self.ocr:
            print("OCR not available, skipping image processing")
            return chunks
        
        try:
            # Load image
            image = Image.open(file_path)
            image_array = np.array(image)
            
            # Perform OCR
            result = self.ocr.ocr(image_array, cls=True)
            
            # Extract text
            extracted_text = []
            for line in result:
                if line:
                    for word_info in line:
                        if len(word_info) >= 2:
                            text = word_info[1][0]
                            confidence = word_info[1][1]
                            if confidence > 0.7:  # Only high confidence text
                                extracted_text.append(text)
            
            if extracted_text:
                combined_text = " ".join(extracted_text)
                chunk = DocumentChunk(
                    doc_id=file_id,
                    text=combined_text,
                    metadata={
                        "type": "image",
                        "filename": filename,
                        "source_path": file_path
                    }
                )
                chunks.append(chunk)
        
        except Exception as e:
            print(f"Error processing image {filename}: {e}")
        
        return chunks
    
    def _ingest_audio_video(self, file_path: str, file_id: str, filename: str, file_type: str) -> List[DocumentChunk]:
        """Extract text from audio/video files using Whisper."""
        chunks = []
        
        if not self.whisper_model:
            print("Whisper not available, skipping audio/video processing")
            return chunks
        
        try:
            # For video files, extract audio first
            audio_path = file_path
            if file_type == 'video':
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
                    audio_path = temp_audio.name
                
                # Extract audio using ffmpeg
                (
                    ffmpeg
                    .input(file_path)
                    .output(audio_path, acodec='pcm_s16le', ac=1, ar='16000')
                    .overwrite_output()
                    .run(quiet=True)
                )
            
            # Transcribe audio
            segments, info = self.whisper_model.transcribe(audio_path, beam_size=5)
            
            for segment in segments:
                if segment.text.strip():
                    timestamp = f"{segment.start:.1f}s-{segment.end:.1f}s"
                    chunk = DocumentChunk(
                        doc_id=file_id,
                        text=segment.text.strip(),
                        metadata={
                            "type": file_type,
                            "timestamp": timestamp,
                            "start_time": segment.start,
                            "end_time": segment.end,
                            "filename": filename,
                            "source_path": file_path
                        }
                    )
                    chunks.append(chunk)
            
            # Clean up temporary audio file if created
            if file_type == 'video' and audio_path != file_path:
                os.unlink(audio_path)
        
        except Exception as e:
            print(f"Error processing {file_type} {filename}: {e}")
        
        return chunks
    
    def _ingest_text(self, file_path: str, file_id: str, filename: str) -> List[DocumentChunk]:
        """Extract text from plain text files."""
        chunks = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if content.strip():
                # Split into paragraphs
                paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
                
                for i, paragraph in enumerate(paragraphs):
                    chunk = DocumentChunk(
                        doc_id=file_id,
                        text=paragraph,
                        metadata={
                            "type": "text",
                            "paragraph": i + 1,
                            "filename": filename,
                            "source_path": file_path
                        }
                    )
                    chunks.append(chunk)
        
        except Exception as e:
            print(f"Error processing text file {filename}: {e}")
        
        return chunks
    
    def _ingest_docx(self, file_path: str, file_id: str, filename: str) -> List[DocumentChunk]:
        """Extract text from Word documents."""
        chunks = []
        
        try:
            from docx import Document
            doc = Document(file_path)
            
            for i, paragraph in enumerate(doc.paragraphs):
                if paragraph.text.strip():
                    chunk = DocumentChunk(
                        doc_id=file_id,
                        text=paragraph.text.strip(),
                        metadata={
                            "type": "docx",
                            "paragraph": i + 1,
                            "filename": filename,
                            "source_path": file_path
                        }
                    )
                    chunks.append(chunk)
        
        except Exception as e:
            print(f"Error processing DOCX {filename}: {e}")
        
        return chunks

# Global ingestion service instance
ingestion_service = IngestionService()
