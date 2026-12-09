import requests
import json
import time

def test_frontend_exact_call():
    """Test with the exact same data structure the frontend sends"""
    print("=== Testing Frontend Exact Call ===")
    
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
                
                # Test with a realistic section ID that might be used in templates
                section_ids_to_test = [
                    "executive_summary",
                    "technical_analysis", 
                    "methodology",
                    "results",
                    "conclusion"
                ]
                
                for section_id in section_ids_to_test:
                    print(f"\n2. Testing section ID: {section_id}")
                    start_time = time.time()
                    
                    # This mimics exactly what the frontend sends
                    response = requests.post(
                        f'http://localhost:8000/api/generate/section/{section_id}',
                        json={
                            'section_info': {
                                'title': 'Test Section',
                                'requirements': {
                                    'tone': 'professional',
                                    'length': 'medium',
                                    'focus': 'test content'
                                }
                            },
                            'query': 'Test Section test content',  # This is how frontend constructs it
                            'max_chunks': 3,
                            'doc_ids': doc_ids
                        },
                        timeout=360  # 6 minutes timeout like frontend
                    )
                    
                    end_time = time.time()
                    duration = end_time - start_time
                    
                    print(f"✓ Request completed in {duration:.2f} seconds")
                    print(f"✓ Status Code: {response.status_code}")
                    
                    if response.status_code == 200:
                        result = response.json()
                        print(f"✓ Success: {result.get('success', False)}")
                        
                        if result.get('success'):
                            text = result.get('text', '')
                            print(f"✓ Generated text length: {len(text)} characters")
                            print(f"✓ Chunks found: {result.get('chunks_found', 0)}")
                            print(f"✓ Citations: {len(result.get('citations', []))}")
                            
                            print(f"📝 Content Preview (first 200 chars):")
                            print(text[:200] + "..." if len(text) > 200 else text)
                            print("-" * 50)
                            
                            return True
                        else:
                            print(f"❌ Generation failed: {result.get('error', 'Unknown error')}")
                            print(f"❌ Full response: {json.dumps(result, indent=2)}")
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

def test_cors_headers():
    """Test CORS headers to see if there might be a CORS issue"""
    print("\n=== Testing CORS Headers ===")
    
    try:
        # Test a simple OPTIONS request
        response = requests.options('http://localhost:8000/api/generate/section/test', timeout=10)
        print(f"✓ OPTIONS request status: {response.status_code}")
        print(f"✓ CORS headers: {dict(response.headers)}")
        
        # Test a simple GET request
        response = requests.get('http://localhost:8000/health', timeout=10)
        print(f"✓ GET request status: {response.status_code}")
        print(f"✓ Response headers: {dict(response.headers)}")
        
    except Exception as e:
        print(f"❌ CORS test failed: {e}")

if __name__ == "__main__":
    print("🚀 Detailed Frontend Debugging\n")
    
    # Test CORS first
    test_cors_headers()
    
    # Test the actual API call
    success = test_frontend_exact_call()
    
    print(f"\n📊 Debug Results:")
    print(f"Frontend API Call: {'✅ SUCCESS' if success else '❌ FAILED'}")
    
    if not success:
        print(f"\n🔍 Next Steps:")
        print(f"1. Check browser console for JavaScript errors")
        print(f"2. Check Network tab in browser dev tools")
        print(f"3. Verify the template section IDs match what's being sent")
        print(f"4. Check if there are any CORS issues")
