import requests
import time

def test_content_generation():
    print("=== Testing Content Generation After Document Removal ===")
    
    # First, get available documents
    print("1. Getting available documents...")
    try:
        docs_response = requests.get('http://localhost:8000/api/generate/documents', timeout=30)
        if docs_response.status_code == 200:
            docs = docs_response.json()
            print(f"✓ Found {len(docs.get('documents', []))} documents")
            
            if docs.get("documents"):
                # Use first 2 documents for testing
                doc_ids = [doc["doc_id"] for doc in docs["documents"][:2]]
                print(f"✓ Using documents: {[doc['filename'] for doc in docs['documents'][:2]]}")
                
                # Test content generation
                print("\n2. Testing content generation...")
                start_time = time.time()
                
                response = requests.post(
                    'http://localhost:8000/api/generate/section/technical_analysis',
                    json={
                        'section_info': {
                            'title': 'Technical Analysis',
                            'requirements': {
                                'tone': 'professional',
                                'length': 'medium',
                                'focus': 'technical concepts and analysis'
                            }
                        },
                        'query': 'technical analysis machine learning',
                        'max_chunks': 3,
                        'doc_ids': doc_ids
                    },
                    timeout=180  # 3 minutes timeout
                )
                
                end_time = time.time()
                duration = end_time - start_time
                
                print(f"✓ Request completed in {duration:.2f} seconds")
                print(f"✓ Status: {response.status_code}")
                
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
                        return False
                else:
                    print(f"❌ HTTP Error: {response.status_code}")
                    print(f"Response: {response.text}")
                    return False
            else:
                print("❌ No documents available for testing")
                return False
        else:
            print(f"❌ Failed to get documents: {docs_response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

def test_template_editing():
    print("\n=== Testing Template Editing ===")
    
    try:
        # Create a simple template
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
        
        print(f"✓ Original template has {len(template['sections'])} sections")
        
        # Test adding a section
        response = requests.post(
            'http://localhost:8000/api/chat/template',
            json={
                'instruction': 'Add a new section for future vision with focus on upcoming trends',
                'template_json': template
            },
            timeout=120
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                updated_template = result.get('template', {})
                print(f"✓ Updated template has {len(updated_template.get('sections', []))} sections")
                print(f"✓ Sections: {[s['title'] for s in updated_template.get('sections', [])]}")
                return True
            else:
                print(f"❌ Template editing failed: {result.get('error', 'Unknown error')}")
                return False
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Testing AI Template Engine Functionality\n")
    
    # Test template editing
    template_success = test_template_editing()
    
    # Test content generation
    content_success = test_content_generation()
    
    print(f"\n📊 Test Results:")
    print(f"Template Editing: {'✅ PASS' if template_success else '❌ FAIL'}")
    print(f"Content Generation: {'✅ PASS' if content_success else '❌ FAIL'}")
    
    if template_success and content_success:
        print(f"\n🎉 All tests passed! The system is working correctly.")
    else:
        print(f"\n⚠️  Some tests failed. Please check the errors above.")
