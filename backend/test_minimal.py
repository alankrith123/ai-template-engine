import requests
import json

def test_minimal_generation():
    print("Testing minimal generation with Ollama directly...")
    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': 'mistral',
                'prompt': 'Write a short business section about testing. Use this context: "This is a test document about business analysis." Cite with [^SOURCE_1].',
                'stream': False
            },
            timeout=30
        )
        print(f'Status: {response.status_code}')
        print(f'Response: {response.json()}')
    except Exception as e:
        print(f'Error: {e}')

def test_with_larger_context():
    print("\nTesting with larger context...")
    try:
        large_context = "This is a test document about business analysis. " * 50  # ~2000 chars
        prompt = f'Write a short business section about testing. Use this context: "{large_context}" Cite with [^SOURCE_1].'
        
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': 'mistral',
                'prompt': prompt,
                'stream': False
            },
            timeout=30
        )
        print(f'Status: {response.status_code}')
        print(f'Response: {response.json()}')
    except Exception as e:
        print(f'Error: {e}')

if __name__ == "__main__":
    test_minimal_generation()
    test_with_larger_context()
