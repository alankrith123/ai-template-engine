import requests

def test_template_editing():
    print("Testing template editing with specific template...")
    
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
        
        if response.status_code == 200:
            result = response.json()
            print(f'Success: {result.get("success", False)}')
            if result.get("success"):
                updated_template = result.get("template", {})
                print(f'Updated sections: {len(updated_template.get("sections", []))}')
                for section in updated_template.get("sections", []):
                    print(f"  - {section.get('title', 'Unknown')}")
            else:
                print(f'Error: {result.get("error", "Unknown error")}')
        else:
            print(f'HTTP Error: {response.status_code}')
            print(f'Response: {response.text}')
            
    except Exception as e:
        print(f'Exception: {e}')

if __name__ == "__main__":
    test_template_editing()
