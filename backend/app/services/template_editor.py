import requests
import json
from typing import Dict, Any, Optional
import re

from app.config import settings

class TemplateEditorService:
    """Service for editing templates using Mistral via Ollama."""
    
    def __init__(self, ollama_url: str = settings.ollama_url):
        self.ollama_url = ollama_url
        self.model_name = settings.ollama_model
        self.scope_context = {}  # Store scope clarification context
    
    def check_ollama_connection(self) -> bool:
        """Check if Ollama is running and Mistral model is available."""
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
    
    def edit_template(self, instruction: str, template_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Edit a template based on user instruction.
        
        Args:
            instruction: User instruction for template modification
            template_json: Current template structure
            
        Returns:
            Dictionary containing updated template or error information
        """
        if not self.check_ollama_connection():
            return {
                "success": False,
                "error": "Ollama model not available. Start Ollama and pull the configured model (OLLAMA_MODEL).",
                "template": template_json
            }
        
        # Create the template editing prompt
        prompt = self._create_template_prompt(instruction, template_json)
        
        try:
            # Call Ollama API
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,  # Lower temperature for more consistent JSON
                        "top_p": 0.8,
                        "max_tokens": 1000  # Limit output size
                    }
                },
                timeout=settings.llm_timeout_seconds
            )
            
            if response.status_code == 200:
                result = response.json()
                generated_text = result.get("response", "")
                
                # Parse the response to extract updated template JSON
                updated_template = self._parse_template_response(generated_text, template_json)
                
                return {
                    "success": True,
                    "template": updated_template,
                    "instruction": instruction
                }
            else:
                return {
                    "success": False,
                    "error": f"Ollama API error: {response.status_code}",
                    "template": template_json
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Template editing error: {str(e)}",
                "template": template_json
            }
    
    def _create_template_prompt(self, instruction: str, template_json: Dict[str, Any]) -> str:
        """Create the prompt for template editing."""
        template_str = json.dumps(template_json, indent=2)
        
        prompt = f"""You are a JSON template editor. Modify the template based on the user instruction.

CURRENT TEMPLATE:
{template_str}

USER INSTRUCTION: {instruction}

Return ONLY valid JSON. No explanations, no markdown, no code blocks.

Template structure: title (string), sections (array with id, title, requirements), requirements (tone, length, focus), output_formats (array), metadata (object).

Return ONLY the updated JSON:"""

        return prompt
    
    def _parse_template_response(self, response: str, fallback_template: Dict[str, Any]) -> Dict[str, Any]:
        """Parse the template response to extract valid JSON."""
        response = response.strip()
        
        parsing_attempts = [
            lambda: self._extract_json_from_code_block(response),
            lambda: self._parse_entire_response(response),
            lambda: self._extract_json_between_braces(response),
            lambda: self._fix_and_parse_json(response)
        ]
        
        for attempt in parsing_attempts:
            try:
                result = attempt()
                if result is not None and self._validate_template_structure(result):
                    return result
            except Exception as e:
                print(f"JSON parsing attempt failed: {e}")
                continue
        
        print(f"All JSON parsing attempts failed. Response was: {response[:200]}...")
        return fallback_template
    
    def _extract_json_from_code_block(self, response: str) -> Optional[Dict[str, Any]]:
        """Extract JSON from markdown code block."""
        json_match = re.search(r'```json\s*(\{.*?\})\s*```', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(1))
        return None
    
    def _parse_entire_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Try to parse the entire response as JSON."""
        if response.startswith('{') and response.endswith('}'):
            return json.loads(response)
        return None
    
    def _extract_json_between_braces(self, response: str) -> Optional[Dict[str, Any]]:
        """Extract JSON content between first { and last }."""
        json_start = response.find('{')
        json_end = response.rfind('}') + 1
        if json_start != -1 and json_end > json_start:
            potential_json = response[json_start:json_end]
            return json.loads(potential_json)
        return None
    
    def _fix_and_parse_json(self, response: str) -> Optional[Dict[str, Any]]:
        """Try to fix common JSON issues and parse."""
        json_start = response.find('{')
        if json_start == -1:
            return None
        
        json_content = response[json_start:]
        json_end = json_content.rfind('}')
        if json_end == -1:
            return None
        
        json_content = json_content[:json_end + 1]
        
        # Fix common JSON issues
        json_content = re.sub(r',(\s*[}\]])', r'\1', json_content)
        json_content = re.sub(r"'([^']*)':", r'"\1":', json_content)
        json_content = re.sub(r":\s*'([^']*)'", r': "\1"', json_content)
        json_content = re.sub(r'}\s*{', r'}, {', json_content)
        json_content = re.sub(r'"\s*\n\s*"', r'",\n  "', json_content)
        
        if json_content.count('{') > json_content.count('}'):
            json_content += '}' * (json_content.count('{') - json_content.count('}'))
        
        lines = json_content.split('\n')
        cleaned_lines = [line for line in lines if line.strip() and not line.strip().startswith('...')]
        json_content = '\n'.join(cleaned_lines)
        
        return json.loads(json_content)
    
    def _validate_template_structure(self, template: Dict[str, Any]) -> bool:
        """Validate that the template has the required structure."""
        try:
            if not isinstance(template, dict):
                return False
            
            if 'title' not in template:
                template['title'] = 'Untitled Document'
            if 'sections' not in template:
                template['sections'] = []
            elif not isinstance(template['sections'], list):
                return False
            if 'output_formats' not in template:
                template['output_formats'] = ['docx']
            if 'metadata' not in template:
                template['metadata'] = {}
            
            return True
        except Exception:
            return False
    
    def create_default_template(self, title: str = "Business Document") -> Dict[str, Any]:
        """Create a default template structure."""
        return {
            "title": title,
            "sections": [
                {
                    "id": "executive_summary",
                    "title": "Executive Summary",
                    "requirements": {
                        "tone": "professional",
                        "length": "medium",
                        "focus": "key findings and recommendations"
                    }
                },
                {
                    "id": "introduction",
                    "title": "Introduction",
                    "requirements": {
                        "tone": "formal",
                        "length": "short",
                        "focus": "context and objectives"
                    }
                },
                {
                    "id": "main_content",
                    "title": "Main Analysis",
                    "requirements": {
                        "tone": "analytical",
                        "length": "long",
                        "focus": "detailed analysis with supporting data"
                    }
                },
                {
                    "id": "conclusion",
                    "title": "Conclusion",
                    "requirements": {
                        "tone": "decisive",
                        "length": "medium",
                        "focus": "summary and next steps"
                    }
                }
            ],
            "output_formats": ["docx", "pptx"],
            "metadata": {
                "author": "AI Template Engine",
                "created_date": "",
                "version": "1.0"
            }
        }
    
    def validate_template(self, template: Dict[str, Any]) -> Dict[str, Any]:
        """Validate template structure and fix common issues."""
        validated = template.copy()
        
        if "title" not in validated:
            validated["title"] = "Untitled Document"
        if "sections" not in validated or not isinstance(validated["sections"], list):
            validated["sections"] = []
        if "output_formats" not in validated:
            validated["output_formats"] = ["docx"]
        if "metadata" not in validated:
            validated["metadata"] = {}
        
        for i, section in enumerate(validated["sections"]):
            if not isinstance(section, dict):
                continue
            
            if "id" not in section:
                section["id"] = f"section_{i+1}"
            if "title" not in section:
                section["title"] = f"Section {i+1}"
            if "requirements" not in section:
                section["requirements"] = {
                    "tone": "professional",
                    "length": "medium",
                    "focus": ""
                }
            
            req = section["requirements"]
            if "tone" not in req:
                req["tone"] = "professional"
            if "length" not in req:
                req["length"] = "medium"
            if "focus" not in req:
                req["focus"] = ""
        
        return validated


# Global template editor service instance
template_editor_service = TemplateEditorService()
