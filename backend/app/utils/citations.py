from typing import Dict, List, Tuple, Optional
import re

class CitationManager:
    """Manages citations and their numbering across documents."""
    
    def __init__(self):
        self.citations: Dict[str, int] = {}  # (doc_id, page/slide/timestamp) -> citation_number
        self.citation_counter = 0
        self.sources: Dict[int, Dict] = {}  # citation_number -> source metadata
    
    def add_citation(self, doc_id: str, page_info: str, source_metadata: Dict) -> int:
        """
        Add a citation and return its number.
        
        Args:
            doc_id: Document identifier
            page_info: Page/slide/timestamp information
            source_metadata: Additional metadata about the source
            
        Returns:
            Citation number
        """
        citation_key = f"{doc_id}_{page_info}"
        
        if citation_key not in self.citations:
            self.citation_counter += 1
            self.citations[citation_key] = self.citation_counter
            self.sources[self.citation_counter] = {
                "doc_id": doc_id,
                "page_info": page_info,
                **source_metadata
            }
        
        return self.citations[citation_key]
    
    def resolve_citations_in_text(self, text: str, chunk_citations: List[Dict]) -> str:
        """
        Replace citation placeholders in text with actual citation numbers.
        
        Args:
            text: Text containing citation placeholders like [^source_id]
            chunk_citations: List of citation metadata for each chunk
            
        Returns:
            Text with resolved citations
        """
        # Find all citation patterns in text
        citation_pattern = r'\[\^(\w+)\]'
        
        def replace_citation(match):
            source_ref = match.group(1)
            
            # Find corresponding chunk citation
            for chunk_cite in chunk_citations:
                if chunk_cite.get('source_ref') == source_ref:
                    citation_num = self.add_citation(
                        chunk_cite['doc_id'],
                        chunk_cite['page_info'],
                        chunk_cite.get('metadata', {})
                    )
                    return f"[^{citation_num}]"
            
            return match.group(0)  # Return original if not found
        
        return re.sub(citation_pattern, replace_citation, text)
    
    def generate_references_section(self) -> str:
        """Generate a formatted references section."""
        if not self.sources:
            return ""
        
        references = ["## References\n"]
        
        for citation_num in sorted(self.sources.keys()):
            source = self.sources[citation_num]
            doc_id = source['doc_id']
            page_info = source['page_info']
            
            # Format based on source type
            source_type = source.get('type', 'unknown')
            filename = source.get('filename', 'Unknown Document')
            
            if source_type == 'pdf':
                ref_text = f"[^{citation_num}]: {filename}, Page {page_info}"
            elif source_type == 'pptx':
                ref_text = f"[^{citation_num}]: {filename}, Slide {page_info}"
            elif source_type in ['audio', 'video']:
                ref_text = f"[^{citation_num}]: {filename}, Timestamp {page_info}"
            else:
                ref_text = f"[^{citation_num}]: {filename}, Section {page_info}"
            
            references.append(ref_text)
        
        return "\n".join(references)
    
    def get_citation_metadata(self, citation_num: int) -> Optional[Dict]:
        """Get metadata for a specific citation number."""
        return self.sources.get(citation_num)
    
    def reset(self):
        """Reset all citations."""
        self.citations.clear()
        self.citation_counter = 0
        self.sources.clear()

# Global citation manager instance
citation_manager = CitationManager()
