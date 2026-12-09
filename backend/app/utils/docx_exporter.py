from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
import re
from typing import Dict, List, Any, Optional
import os
from datetime import datetime

from app.config import settings

class DocxExporter:
    """Handles exporting generated content to DOCX format."""
    
    def __init__(self):
        pass
    
    def create_document(self, 
                       template_data: Dict[str, Any], 
                       sections_content: Dict[str, Dict], 
                       references: str = "") -> str:
        """
        Create a DOCX document from template and generated content.
        
        Args:
            template_data: Template configuration
            sections_content: Generated content for each section
            references: References section content
            
        Returns:
            Path to the generated DOCX file
        """
        # Create new document
        doc = Document()
        
        # Set document properties
        doc.core_properties.title = template_data.get('title', 'Generated Document')
        doc.core_properties.author = template_data.get('metadata', {}).get('author', 'AI Template Engine')
        doc.core_properties.created = datetime.now()
        
        # Add title
        title = doc.add_heading(template_data.get('title', 'Generated Document'), 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Add metadata
        metadata = template_data.get('metadata', {})
        if metadata:
            doc.add_paragraph()  # Add space
            meta_para = doc.add_paragraph()
            meta_para.add_run(f"Generated: {datetime.now().strftime('%B %d, %Y')}")
            if metadata.get('author'):
                meta_para.add_run(f" | Author: {metadata['author']}")
            meta_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        doc.add_page_break()
        
        # Add sections
        sections = template_data.get('sections', [])
        for section in sections:
            section_id = section.get('id', '')
            section_title = section.get('title', 'Untitled Section')
            
            # Add section heading
            heading = doc.add_heading(section_title, 1)
            
            # Add section content if available
            if section_id in sections_content:
                content_data = sections_content[section_id]
                content_text = content_data.get('text', '')
                
                if content_text:
                    # Process and add content
                    self._add_formatted_content(doc, content_text)
                else:
                    # Placeholder for missing content
                    placeholder = doc.add_paragraph("[Content to be generated]")
                    placeholder.italic = True
            else:
                # Placeholder for missing section
                placeholder = doc.add_paragraph("[Content to be generated]")
                placeholder.italic = True
            
            doc.add_paragraph()  # Add space between sections
        
        # Add references if provided
        if references and references.strip():
            doc.add_page_break()
            self._add_references_section(doc, references)
        
        # Save document
        filename = self._generate_filename(template_data.get('title', 'document'), 'docx')
        filepath = str(settings.exports_dir / filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        doc.save(filepath)
        return filepath
    
    def _add_formatted_content(self, doc: Document, content: str) -> None:
        """Add formatted content to document, handling citations and formatting."""
        # Split content into paragraphs
        paragraphs = content.split('\n\n')
        
        for para_text in paragraphs:
            para_text = para_text.strip()
            if not para_text:
                continue
            
            # Check if it's a heading (starts with #)
            if para_text.startswith('#'):
                level = 0
                while para_text.startswith('#'):
                    level += 1
                    para_text = para_text[1:].strip()
                
                # Add as heading (limit to level 6)
                doc.add_heading(para_text, min(level, 6))
            else:
                # Add as paragraph
                para = doc.add_paragraph()
                self._add_formatted_text(para, para_text)
    
    def _add_formatted_text(self, paragraph, text: str) -> None:
        """Add formatted text to paragraph, handling bold, italic, and citations."""
        # Simple formatting support
        parts = re.split(r'(\*\*.*?\*\*|\*.*?\*|\[.*?\])', text)
        
        for part in parts:
            if part.startswith('**') and part.endswith('**'):
                # Bold text
                run = paragraph.add_run(part[2:-2])
                run.bold = True
            elif part.startswith('*') and part.endswith('*'):
                # Italic text
                run = paragraph.add_run(part[1:-1])
                run.italic = True
            elif part.startswith('[^') and part.endswith(']'):
                # Citation - make it superscript
                run = paragraph.add_run(part)
                run.font.superscript = True
                run.font.size = Pt(8)
            else:
                # Regular text
                paragraph.add_run(part)
    
    def _add_references_section(self, doc: Document, references: str) -> None:
        """Add references section to document."""
        # Add references heading
        doc.add_heading('References', 1)
        
        # Split references into lines
        ref_lines = references.split('\n')
        
        for line in ref_lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Add each reference as a paragraph
            para = doc.add_paragraph()
            self._add_formatted_text(para, line)
    
    def _generate_filename(self, title: str, extension: str) -> str:
        """Generate a safe filename from title."""
        # Clean title for filename
        safe_title = re.sub(r'[^\w\s-]', '', title)
        safe_title = re.sub(r'\s+', '_', safe_title)
        safe_title = safe_title[:50]  # Limit length
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"{safe_title}_{timestamp}.{extension}"
