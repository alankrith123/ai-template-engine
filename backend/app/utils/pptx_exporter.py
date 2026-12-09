from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
import re
from typing import Dict, List, Any, Optional
import os
from datetime import datetime

from app.config import settings

class PptxExporter:
    """Handles exporting generated content to PPTX format."""
    
    def __init__(self):
        pass
    
    def create_presentation(self, 
                          template_data: Dict[str, Any], 
                          sections_content: Dict[str, Dict], 
                          references: str = "") -> str:
        """
        Create a PPTX presentation from template and generated content.
        
        Args:
            template_data: Template configuration
            sections_content: Generated content for each section
            references: References section content
            
        Returns:
            Path to the generated PPTX file
        """
        # Create new presentation
        prs = Presentation()
        
        # Add title slide
        self._add_title_slide(prs, template_data)
        
        # Add content slides for each section
        sections = template_data.get('sections', [])
        for section in sections:
            section_id = section.get('id', '')
            section_title = section.get('title', 'Untitled Section')
            
            if section_id in sections_content:
                content_data = sections_content[section_id]
                content_text = content_data.get('text', '')
                
                if content_text:
                    self._add_content_slide(prs, section_title, content_text)
                else:
                    self._add_placeholder_slide(prs, section_title)
            else:
                self._add_placeholder_slide(prs, section_title)
        
        # Add references slide if provided
        if references and references.strip():
            self._add_references_slide(prs, references)
        
        # Save presentation
        filename = self._generate_filename(template_data.get('title', 'presentation'), 'pptx')
        filepath = str(settings.exports_dir / filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        prs.save(filepath)
        return filepath
    
    def _add_title_slide(self, prs: Presentation, template_data: Dict[str, Any]) -> None:
        """Add title slide to presentation."""
        slide_layout = prs.slide_layouts[0]  # Title slide layout
        slide = prs.slides.add_slide(slide_layout)
        
        title = slide.shapes.title
        subtitle = slide.placeholders[1]
        
        title.text = template_data.get('title', 'Generated Presentation')
        
        # Add subtitle with metadata
        metadata = template_data.get('metadata', {})
        subtitle_text = f"Generated: {datetime.now().strftime('%B %d, %Y')}"
        if metadata.get('author'):
            subtitle_text += f"\nBy: {metadata['author']}"
        
        subtitle.text = subtitle_text
    
    def _add_content_slide(self, prs: Presentation, title: str, content: str) -> None:
        """Add content slide with title and bullet points."""
        slide_layout = prs.slide_layouts[1]  # Title and content layout
        slide = prs.slides.add_slide(slide_layout)
        
        title_shape = slide.shapes.title
        content_shape = slide.placeholders[1]
        
        title_shape.text = title
        
        # Process content into bullet points
        bullet_points = self._extract_bullet_points(content)
        
        text_frame = content_shape.text_frame
        text_frame.clear()
        
        for i, point in enumerate(bullet_points):
            if i == 0:
                p = text_frame.paragraphs[0]
            else:
                p = text_frame.add_paragraph()
            
            p.text = point
            p.level = 0
            
            # Format citations
            if '[^' in point:
                for run in p.runs:
                    if '[^' in run.text:
                        run.font.size = Pt(10)
                        run.font.color.rgb = RGBColor(128, 128, 128)
    
    def _add_placeholder_slide(self, prs: Presentation, title: str) -> None:
        """Add placeholder slide for missing content."""
        slide_layout = prs.slide_layouts[1]  # Title and content layout
        slide = prs.slides.add_slide(slide_layout)
        
        title_shape = slide.shapes.title
        content_shape = slide.placeholders[1]
        
        title_shape.text = title
        content_shape.text = "[Content to be generated]"
        
        # Style placeholder text
        text_frame = content_shape.text_frame
        for paragraph in text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.italic = True
                run.font.color.rgb = RGBColor(128, 128, 128)
    
    def _add_references_slide(self, prs: Presentation, references: str) -> None:
        """Add references slide."""
        slide_layout = prs.slide_layouts[1]  # Title and content layout
        slide = prs.slides.add_slide(slide_layout)
        
        title_shape = slide.shapes.title
        content_shape = slide.placeholders[1]
        
        title_shape.text = "References"
        
        # Extract reference lines
        ref_lines = [line.strip() for line in references.split('\n') 
                    if line.strip() and not line.strip().startswith('#')]
        
        text_frame = content_shape.text_frame
        text_frame.clear()
        
        for i, ref_line in enumerate(ref_lines[:10]):  # Limit to 10 references per slide
            if i == 0:
                p = text_frame.paragraphs[0]
            else:
                p = text_frame.add_paragraph()
            
            p.text = ref_line
            p.level = 0
            
            # Format reference text
            for run in p.runs:
                run.font.size = Pt(12)
    
    def _extract_bullet_points(self, content: str) -> List[str]:
        """Extract bullet points from content text."""
        # Split content into paragraphs
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        
        bullet_points = []
        
        for para in paragraphs:
            # Skip headings
            if para.startswith('#'):
                continue
            
            # Split long paragraphs into sentences
            sentences = re.split(r'[.!?]+', para)
            
            for sentence in sentences:
                sentence = sentence.strip()
                if sentence and len(sentence) > 10:
                    # Limit bullet point length
                    if len(sentence) > 150:
                        # Try to split at a logical point
                        words = sentence.split()
                        if len(words) > 15:
                            mid_point = len(words) // 2
                            first_half = ' '.join(words[:mid_point]) + '...'
                            second_half = '...' + ' '.join(words[mid_point:])
                            bullet_points.extend([first_half, second_half])
                        else:
                            bullet_points.append(sentence[:147] + '...')
                    else:
                        bullet_points.append(sentence)
        
        # Limit total bullet points per slide
        return bullet_points[:8]
    
    def _generate_filename(self, title: str, extension: str) -> str:
        """Generate a safe filename from title."""
        # Clean title for filename
        safe_title = re.sub(r'[^\w\s-]', '', title)
        safe_title = re.sub(r'\s+', '_', safe_title)
        safe_title = safe_title[:50]  # Limit length
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"{safe_title}_{timestamp}.{extension}"
