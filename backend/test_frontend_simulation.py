import requests
import json
import time

def test_frontend_simulation():
    """Simulate the exact frontend request to see what happens"""
    print("=== Simulating Frontend Request ===")
    
    # Get documents first
    print("1. Getting documents...")
    docs_response = requests.get('http://localhost:8000/api/generate/documents', timeout=30)
    if docs_response.status_code != 200:
        print(f"❌ Failed to get documents: {docs_response.status_code}")
        return False
    
    docs = docs_response.json()
    doc_ids = [doc["doc_id"] for doc in docs["documents"][:2]]
    print(f"✓ Using documents: {[doc['filename'] for doc in docs['documents'][:2]]}")
    
    # Test with the exact same data structure the frontend sends
    print("\n2. Testing frontend simulation...")
    
    # This is exactly what the frontend sends
    frontend_request = {
        'section_info': {
            'id': 'executive_summary',
            'title': 'Executive Summary',
            'requirements': {
                'tone': 'professional',
                'length': 'medium',
                'focus': 'key findings and recommendations'
            }
        },
        'query': 'Executive Summary key findings and recommendations',
        'max_chunks': 3,
        'doc_ids': doc_ids
    }
    
    print(f"Frontend request data: {json.dumps(frontend_request, indent=2)}")
    
    try:
        response = requests.post(
            'http://localhost:8000/api/generate/section/executive_summary',
            json=frontend_request,
            timeout=360
        )
        
        print(f"✓ Status Code: {response.status_code}")
        print(f"✓ Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✓ Success: {result.get('success', False)}")
            print(f"✓ Text length: {len(result.get('text', ''))}")
            return True
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"❌ Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Frontend Simulation Test\n")
    
    success = test_frontend_simulation()
    
    print(f"\n📊 Results:")
    print(f"Frontend Simulation: {'✅ SUCCESS' if success else '❌ FAILED'}")
    
    if not success:
        print(f"\n🔍 This suggests the issue is in the frontend-backend integration")
        print(f"Possible causes:")
        print(f"1. CORS issues")
        print(f"2. Request format differences")
        print(f"3. Backend error handling differences")
        print(f"4. Network/proxy issues")

