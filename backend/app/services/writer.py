import requests
import json
from typing import Dict, List, Any, Optional, Tuple
import re

from app.config import settings

class WriterService:
    """Service for generating content using Mistral via Ollama."""
    
    def __init__(self, ollama_url: str = settings.ollama_url):
        self.ollama_url = ollama_url
        self.model_name = settings.ollama_model
    
    def check_ollama_connection(self) -> bool:
        """Check if Ollama is running and Phi-3 model is available."""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                for model in models:
                    if model.get("name", "").split(":")[0] == self.model_name.split(":")[0]:
                        return True
            return False
        except Exception as e:
            print(f"Ollama connection error: {e}")
            return False
    
    def generate_section(self, 
                        section_info: Dict[str, Any], 
                        relevant_chunks: List[Dict[str, Any]],
                        context: str = "") -> Dict[str, Any]:
        """
        Generate content for a section using retrieved chunks.
        
        Args:
            section_info: Information about the section to generate
            relevant_chunks: List of relevant document chunks
            context: Additional context for generation
            
        Returns:
            Dictionary containing generated content and metadata
        """
        if not self.check_ollama_connection():
            return {
                "success": False,
                "error": "Ollama model not available. Start Ollama and pull the configured model (OLLAMA_MODEL).",
                "text": "",
                "citations": []
            }
        
        # Prepare context from chunks
        chunk_context = self._prepare_chunk_context(relevant_chunks)
        # Create the prompt
        prompt = self._create_writer_prompt(section_info, chunk_context, context)
        try:
            # Call Ollama API
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "max_tokens": 150
                    }
                },
                timeout=settings.llm_timeout_seconds
            )
            if response.status_code == 200:
                result = response.json()
                generated_text = result.get("response", "")
                # Parse the response to extract JSON plan and rendered text
                parsed_result = self._parse_writer_response(generated_text, relevant_chunks)
                return {
                    "success": True,
                    "text": parsed_result["text"],
                    "citations": parsed_result["citations"],
                    "plan": parsed_result.get("plan", {}),
                    "chunks_used": len(relevant_chunks)
                }
            else:
                return {
                    "success": False,
                    "error": f"Ollama API error: {response.status_code}",
                    "text": "",
                    "citations": []
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Generation error: {str(e)}",
                "text": "",
                "citations": []
            }
    
    def _prepare_chunk_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Prepare context string from document chunks."""
        if not chunks:
            return "No relevant information found."
        
        context_parts = []
        for i, chunk in enumerate(chunks):
            metadata = chunk.get('metadata', {})
            source_info = self._format_source_info(metadata)
            
            context_parts.append(f"[SOURCE_{i+1}] {source_info}\n{chunk['text']}\n")
        
        return "\n".join(context_parts)
    
    def _format_source_info(self, metadata: Dict[str, Any]) -> str:
        """Format source information for context."""
        doc_type = metadata.get('type', 'unknown')
        filename = metadata.get('filename', 'Unknown')
        
        if doc_type == 'pdf':
            return f"({filename}, Page {metadata.get('page', '?')})"
        elif doc_type == 'pptx':
            return f"({filename}, Slide {metadata.get('slide', '?')})"
        elif doc_type in ['audio', 'video']:
            return f"({filename}, {metadata.get('timestamp', '?')})"
        elif doc_type == 'excel':
            return f"({filename}, Sheet: {metadata.get('sheet', '?')})"
        else:
            return f"({filename})"
    
    def _create_writer_prompt(self, 
                             section_info: Dict[str, Any], 
                             chunk_context: str, 
                             additional_context: str = "") -> str:
        """Create the prompt for content generation."""
        
        section_title = section_info.get('title', 'Untitled Section')
        requirements = section_info.get('requirements', {})
        tone = requirements.get('tone', 'professional')
        length = requirements.get('length', 'medium')
        focus = requirements.get('focus', '')
        
        # Truncate context if too long
        max_context_length = 800  # Reduced for faster processing
        if len(chunk_context) > max_context_length:
            chunk_context = chunk_context[:max_context_length] + "..."
        
        # Create a simplified but effective prompt
        prompt = f"""Write a {section_title} section for a business document.

Requirements: {tone} tone, {length} length, focus on {focus}

Use the provided document content. Cite sources with [^SOURCE_X].

Document content:
{chunk_context}

{additional_context}

Write the section:"""

        return prompt
    
    def _parse_writer_response(self, response: str, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Parse the writer response to extract text and citations."""
        result = {
            "text": "",
            "citations": [],
            "plan": {}
        }
        
        try:
            # Since we simplified the prompt, the response should be the text directly
            result["text"] = response.strip()
            
            # Extract citation information
            result["citations"] = self._extract_citations(result["text"], chunks)
            
        except Exception as e:
            print(f"Error parsing writer response: {e}")
            result["text"] = response.strip()
        
        return result
    
    def _extract_citations(self, text: str, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract citation information from generated text."""
        citations = []
        
        # Find all SOURCE_X citations in text - fix the regex pattern
        source_pattern = r'\[\^SOURCE_(\d+)\]'
        matches = re.findall(source_pattern, text)
        
        for source_num in set(matches):
            try:
                chunk_index = int(source_num) - 1
                chunk = chunks[chunk_index]
                metadata = chunk.get('metadata', {})
                # Extract a brief snippet of the source content
                source_text = chunk.get('text', '')
                if len(source_text) > 200:
                    source_text = source_text[:200] + "..."
                citation_info = {
                    "source_ref": f"SOURCE_{source_num}",
                    "doc_id": chunk.get('doc_id', None),
                    "page_info": self._get_page_info(metadata),
                    "source_snippet": source_text,
                    "relevance_score": chunk.get('score', 0.0),
                    "metadata": {
                        "type": metadata.get('type', 'unknown'),
                        "filename": metadata.get('filename', 'Unknown'),
                        "full_path": f"{metadata.get('filename', 'Unknown')} - {self._get_page_info(metadata)}"
                    }
                }
                citations.append(citation_info)
            except (ValueError, IndexError, KeyError):
                continue
        
        return citations
    
    def _get_page_info(self, metadata: Dict[str, Any]) -> str:
        """Extract page/slide/timestamp info from metadata."""
        doc_type = metadata.get('type', 'unknown')
        if doc_type == 'pdf':
            return str(metadata.get('page', '?'))
        elif doc_type == 'pptx':
            return str(metadata.get('slide', '?'))
        elif doc_type in ['audio', 'video']:
            return str(metadata.get('timestamp', '?'))
        elif doc_type == 'excel':
            return str(metadata.get('sheet', '?'))
        else:
            return str(metadata.get('paragraph', '1'))

    def _get_detailed_page_info(self, metadata: Dict[str, Any]) -> str:
        """Get detailed page information with context."""
        doc_type = metadata.get('type', 'unknown')
        filename = metadata.get('filename', 'Unknown Document')
        if doc_type == 'pdf':
            page_num = metadata.get('page', '?')
            return f"Page {page_num} of {filename}"
        elif doc_type == 'pptx':
            slide_num = metadata.get('slide', '?')
            return f"Slide {slide_num} of {filename}"
        elif doc_type in ['audio', 'video']:
            timestamp = metadata.get('timestamp', '?')
            return f"Timestamp {timestamp} in {filename}"
        elif doc_type == 'excel':
            sheet = metadata.get('sheet', '?')
            return f"Sheet '{sheet}' in {filename}"
        else:
            paragraph = metadata.get('paragraph', '1')
            return f"Paragraph {paragraph} of {filename}"

    def _get_document_type_description(self, doc_type: str) -> str:
        """Get human-readable document type description."""
        type_descriptions = {
            'pdf': 'PDF Document',
            'pptx': 'PowerPoint Presentation',
            'docx': 'Word Document',
            'excel': 'Excel Spreadsheet',
            'image': 'Image File',
            'audio': 'Audio File',
            'video': 'Video File',
            'text': 'Text Document'
        }
        return type_descriptions.get(doc_type, 'Unknown Document Type')

# Global writer service instance
writer_service = WriterService()
