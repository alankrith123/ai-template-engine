import requests
import json

def test_simple_generation():
    print("Testing simple Ollama generation...")
    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': 'mistral',
                'prompt': 'Return only this JSON: {"title": "Test", "sections": []}',
                'stream': False
            },
            timeout=30
        )
        print(f'Status: {response.status_code}')
        print(f'Response: {response.json()}')
    except Exception as e:
        print(f'Error: {e}')

def test_template_edit():
    print("\nTesting template edit with simple prompt...")
    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': 'mistral',
                'prompt': 'You are a JSON editor. Return only valid JSON. Current template: {"title": "Test", "sections": []}. User instruction: Add a new section. Return the updated JSON only.',
                'stream': False
            },
            timeout=30
        )
        print(f'Status: {response.status_code}')
        print(f'Response: {response.json()}')
    except Exception as e:
        print(f'Error: {e}')

if __name__ == "__main__":
    test_simple_generation()
    test_template_edit()
