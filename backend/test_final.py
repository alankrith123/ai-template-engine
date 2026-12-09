import requests
import time

def test_final_generation():
    print("Testing final content generation with document selection...")
    
    start_time = time.time()
    try:
        response = requests.post(
            'http://localhost:8000/api/generate/section/technical_skills',
            json={
                'section_info': {
                    'title': 'Technical Skills Analysis',
                    'requirements': {
                        'tone': 'professional',
                        'length': 'medium',
                        'focus': 'programming languages and technical expertise'
                    }
                },
                'query': 'programming languages technical skills',
                'max_chunks': 3,
                'doc_ids': ['c74c9de4-ea81-4142-9f27-7f87dbb02424', '95616120-4b66-476b-9f36-114237c799cc']
            },
            timeout=120
        )
        end_time = time.time()
        
        print(f'Status: {response.status_code}')
        result = response.json()
        print(f'Success: {result.get("success", False)}')
        print(f'Text length: {len(result.get("text", ""))} chars')
        print(f'Chunks found: {result.get("chunks_found", 0)}')
        print(f'Citations: {len(result.get("citations", []))}')
        print(f'Time taken: {end_time - start_time:.2f} seconds')
        
        if result.get("success"):
            print(f'\nGenerated content preview:')
            print(result.get("text", "")[:300] + "...")
        
    except Exception as e:
        print(f'Error: {e}')

if __name__ == "__main__":
    test_final_generation()
