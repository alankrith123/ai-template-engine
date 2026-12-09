import requests
import time
import json

def test_ollama_timing():
    print("Testing Ollama response timing...")
    
    # Test with a simple prompt first
    simple_prompt = "Write a short paragraph about technical skills."
    
    start_time = time.time()
    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': 'mistral',
                'prompt': simple_prompt,
                'stream': False
            },
            timeout=60
        )
        end_time = time.time()
        
        if response.status_code == 200:
            duration = end_time - start_time
            print(f"Simple prompt took: {duration:.2f} seconds")
            print(f"Response length: {len(response.json().get('response', ''))} characters")
        else:
            print(f"Error: {response.status_code}")
            
    except Exception as e:
        print(f"Error: {e}")

def test_with_context():
    print("\nTesting with document context...")
    
    # Simulate document context
    context = """
    [SOURCE_1] (resume.pdf, Page 1)
    GINIKUNTA SAI KARTHIK GOUD
    +91 9704644850 ⋄ Chennai, India
    sg5609@srmist.edu.in ⋄ linkedin.com/in/
    
    TECHNICAL SKILLS:
    • Programming Languages: Python, Java, C++, JavaScript, SQL
    • Frameworks: React, Node.js, Django, Flask
    • Databases: MySQL, MongoDB, PostgreSQL
    • Cloud Platforms: AWS, Azure, Google Cloud
    • Tools: Git, Docker, Kubernetes, Jenkins
    """
    
    prompt = f"""Write a Technical Skills section for a business document.

Requirements: professional tone, short length, focus on technical skills

Use the provided document content. Cite sources with [^SOURCE_X].

Document content:
{context}

Write the section:"""
    
    start_time = time.time()
    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': 'mistral',
                'prompt': prompt,
                'stream': False
            },
            timeout=120  # 2 minutes timeout
        )
        end_time = time.time()
        
        if response.status_code == 200:
            duration = end_time - start_time
            print(f"Context prompt took: {duration:.2f} seconds")
            result = response.json()
            print(f"Response length: {len(result.get('response', ''))} characters")
            print(f"Response preview: {result.get('response', '')[:200]}...")
        else:
            print(f"Error: {response.status_code}")
            
    except Exception as e:
        print(f"Error: {e}")

def test_backend_timing():
    print("\nTesting backend API timing...")
    
    start_time = time.time()
    try:
        response = requests.post(
            'http://localhost:8000/api/generate/section/test_section',
            json={
                'section_info': {
                    'title': 'Technical Skills',
                    'requirements': {
                        'tone': 'professional',
                        'length': 'short',
                        'focus': 'technical skills'
                    }
                },
                'query': 'technical skills',
                'max_chunks': 2,
                'doc_ids': ['c74c9de4-ea81-4142-9f27-7f87dbb02424']
            },
            timeout=120  # 2 minutes timeout
        )
        end_time = time.time()
        
        if response.status_code == 200:
            duration = end_time - start_time
            print(f"Backend API took: {duration:.2f} seconds")
            result = response.json()
            print(f"Success: {result.get('success', False)}")
            if result.get('success'):
                print(f"Generated text length: {len(result.get('text', ''))} characters")
            else:
                print(f"Error: {result.get('error', 'Unknown error')}")
        else:
            print(f"HTTP Error: {response.status_code}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_ollama_timing()
    test_with_context()
    test_backend_timing()
