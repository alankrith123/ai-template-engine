import requests
import json

def test_template_editing():
    print("=== Testing Template Editing ===")
    
    template = {
        'title': 'Test Document',
        'sections': [
            {
                'id': 'executive_summary',
                'title': 'Executive Summary',
                'requirements': {
                    'tone': 'professional',
                    'length': 'medium',
                    'focus': 'key findings'
                }
            }
        ],
        'output_formats': ['docx'],
        'metadata': {}
    }
    
    print(f"Original template has {len(template['sections'])} sections")
    
    try:
        response = requests.post(
            'http://localhost:8000/api/chat/template',
            json={
                'instruction': 'Add a new section for future vision',
                'template_json': template
            },
            timeout=120
        )
        
        print(f'Status: {response.status_code}')
        result = response.json()
        print(f'Success: {result.get("success", False)}')
        
        if result.get("success"):
            updated_template = result.get("template", {})
            print(f'Updated template has {len(updated_template.get("sections", []))} sections')
            print(f'Sections: {[s["title"] for s in updated_template.get("sections", [])]}')
        else:
            print(f'Error: {result.get("error", "Unknown error")}')
            
    except Exception as e:
        print(f'Exception: {e}')

def test_content_generation():
    print("\n=== Testing Content Generation ===")
    
    try:
        # First check if we have documents
        docs_response = requests.get('http://localhost:8000/api/generate/documents', timeout=10)
        if docs_response.status_code == 200:
            docs = docs_response.json()
            print(f'Available documents: {len(docs.get("documents", []))}')
            if docs.get("documents"):
                doc_ids = [doc["doc_id"] for doc in docs["documents"][:2]]  # Use first 2 docs
                print(f'Using documents: {doc_ids}')
                
                # Test content generation
                response = requests.post(
                    'http://localhost:8000/api/generate/section/test_section',
                    json={
                        'section_info': {
                            'title': 'Test Section',
                            'requirements': {
                                'tone': 'professional',
                                'length': 'short',
                                'focus': 'testing'
                            }
                        },
                        'query': 'test content',
                        'max_chunks': 2,
                        'doc_ids': doc_ids
                    },
                    timeout=120
                )
                
                print(f'Status: {response.status_code}')
                result = response.json()
                print(f'Success: {result.get("success", False)}')
                
                if result.get("success"):
                    print(f'Generated text length: {len(result.get("text", ""))} chars')
                    print(f'Chunks found: {result.get("chunks_found", 0)}')
                else:
                    print(f'Error: {result.get("error", "Unknown error")}')
            else:
                print('No documents available for testing')
        else:
            print(f'Failed to get documents: {docs_response.status_code}')
            
    except Exception as e:
        print(f'Exception: {e}')

def test_ollama_connection():
    print("\n=== Testing Ollama Connection ===")
    
    try:
        response = requests.get('http://localhost:11434/api/tags', timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            mistral_available = any("mistral" in model.get("name", "").lower() for model in models)
            print(f'Ollama connected: True')
            print(f'Mistral available: {mistral_available}')
            print(f'Models: {[model["name"] for model in models]}')
        else:
            print(f'Ollama connection failed: {response.status_code}')
    except Exception as e:
        print(f'Ollama connection error: {e}')

if __name__ == "__main__":
    test_ollama_connection()
    test_template_editing()
    test_content_generation()
