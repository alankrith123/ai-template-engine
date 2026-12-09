import requests
import json
import time

def test_exact_frontend_request():
    """Test the exact request that the frontend is making"""
    print("=== Testing Exact Frontend Request ===")
    
    # First, get available documents
    print("1. Getting available documents...")
    try:
        docs_response = requests.get('http://localhost:8000/api/generate/documents', timeout=30)
        if docs_response.status_code == 200:
            docs = docs_response.json()
            print(f"✓ Found {len(docs.get('documents', []))} documents")
            
            if docs.get("documents"):
                # Use first 2 documents for testing (same as frontend)
                doc_ids = [doc["doc_id"] for doc in docs["documents"][:2]]
                print(f"✓ Using documents: {[doc['filename'] for doc in docs['documents'][:2]]}")
                
                # Test the exact request that frontend makes
                print("\n2. Testing exact frontend request...")
                start_time = time.time()
                
                # This is the exact request the frontend makes
                response = requests.post(
                    'http://localhost:8000/api/generate/section/executive_summary',
                    json={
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
                    },
                    timeout=360
                )
                
                end_time = time.time()
                duration = end_time - start_time
                
                print(f"✓ Request completed in {duration:.2f} seconds")
                print(f"✓ Status Code: {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"✓ Success: {result.get('success', False)}")
                    print(f"✓ Response: {json.dumps(result, indent=2)}")
                    return True
                else:
                    print(f"❌ HTTP Error: {response.status_code}")
                    print(f"❌ Response Text: {response.text}")
                    return False
            else:
                print("❌ No documents available for testing")
                return False
        else:
            print(f"❌ Failed to get documents: {docs_response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🚀 Testing Exact Frontend Request\n")
    
    success = test_exact_frontend_request()
    
    print(f"\n📊 Test Results:")
    print(f"Exact Frontend Request: {'✅ SUCCESS' if success else '❌ FAILED'}")
