import requests
import json
import time

def test_frontend_api_call():
    """Test the exact API call that the frontend makes"""
    print("=== Testing Frontend API Call ===")
    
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
                
                # Test the exact API call that frontend makes
                print("\n2. Testing frontend API call...")
                start_time = time.time()
                
                # This is the exact call the frontend makes
                response = requests.post(
                    'http://localhost:8000/api/generate/section/test_section',
                    json={
                        'section_info': {
                            'title': 'Test Section',
                            'requirements': {
                                'tone': 'professional',
                                'length': 'medium',
                                'focus': 'test content'
                            }
                        },
                        'query': 'Test Section test content',
                        'max_chunks': 3,
                        'doc_ids': doc_ids
                    },
                    timeout=360  # 6 minutes timeout like frontend
                )
                
                end_time = time.time()
                duration = end_time - start_time
                
                print(f"✓ Request completed in {duration:.2f} seconds")
                print(f"✓ Status Code: {response.status_code}")
                print(f"✓ Response Headers: {dict(response.headers)}")
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"✓ Success: {result.get('success', False)}")
                    
                    if result.get('success'):
                        text = result.get('text', '')
                        print(f"✓ Generated text length: {len(text)} characters")
                        print(f"✓ Chunks found: {result.get('chunks_found', 0)}")
                        print(f"✓ Citations: {len(result.get('citations', []))}")
                        
                        print(f"\n📝 Generated Content Preview:")
                        print("-" * 50)
                        print(text[:400] + "..." if len(text) > 400 else text)
                        print("-" * 50)
                        
                        return True
                    else:
                        print(f"❌ Generation failed: {result.get('error', 'Unknown error')}")
                        print(f"❌ Full response: {json.dumps(result, indent=2)}")
                        return False
                else:
                    print(f"❌ HTTP Error: {response.status_code}")
                    print(f"❌ Response Text: {response.text}")
                    return False
            else:
                print("❌ No documents available for testing")
                return False
        else:
            print(f"❌ Failed to get documents: {docs_response.status_code}")
            print(f"❌ Response: {docs_response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_health_endpoint():
    """Test the health endpoint to see if services are running"""
    print("\n=== Testing Health Endpoints ===")
    
    try:
        # Test main health
        health_response = requests.get('http://localhost:8000/health', timeout=10)
        print(f"✓ Main health: {health_response.status_code} - {health_response.json()}")
        
        # Test generate health
        gen_health_response = requests.get('http://localhost:8000/api/generate/health', timeout=10)
        print(f"✓ Generate health: {gen_health_response.status_code}")
        if gen_health_response.status_code == 200:
            health_data = gen_health_response.json()
            print(f"  - Ollama connected: {health_data.get('ollama_connected', False)}")
            print(f"  - Model: {health_data.get('model', 'Unknown')}")
            print(f"  - Status: {health_data.get('status', 'Unknown')}")
            print(f"  - Index stats: {health_data.get('index_stats', {})}")
        else:
            print(f"  - Error: {gen_health_response.text}")
            
    except Exception as e:
        print(f"❌ Health check failed: {e}")

if __name__ == "__main__":
    print("🚀 Debugging Frontend Generation Issue\n")
    
    # Test health first
    test_health_endpoint()
    
    # Test the actual API call
    success = test_frontend_api_call()
    
    print(f"\n📊 Debug Results:")
    print(f"Frontend API Call: {'✅ SUCCESS' if success else '❌ FAILED'}")
    
    if not success:
        print(f"\n🔍 Troubleshooting Tips:")
        print(f"1. Check if Ollama is running: ollama list")
        print(f"2. Check if Mistral model is available: ollama pull mistral")
        print(f"3. Check backend logs for errors")
        print(f"4. Verify documents are uploaded and indexed")