import requests
import time

def test_documents_endpoint():
    print("Testing documents endpoint...")
    
    start = time.time()
    try:
        response = requests.get('http://localhost:8000/api/generate/documents', timeout=30)
        end = time.time()
        
        print(f'Status: {response.status_code}')
        print(f'Time: {end-start:.2f}s')
        
        if response.status_code == 200:
            result = response.json()
            print(f'Success: {result.get("success", False)}')
            print(f'Documents: {len(result.get("documents", []))}')
            
            if result.get("documents"):
                print("Available documents:")
                for doc in result["documents"]:
                    print(f"  - {doc['filename']} ({doc['type']}, {doc['chunks']} chunks)")
        else:
            print(f'Error: {response.text}')
            
    except Exception as e:
        print(f'Exception: {e}')

if __name__ == "__main__":
    test_documents_endpoint()
