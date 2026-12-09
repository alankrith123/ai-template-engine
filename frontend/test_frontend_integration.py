"""
Test script to verify frontend-backend integration
"""
import requests
import time

def test_frontend_endpoints():
    print("🧪 Testing Frontend-Backend Integration")
    print("=" * 50)
    
    # Test 1: Documents endpoint
    print("1. Testing documents endpoint...")
    try:
        response = requests.get('http://localhost:8000/api/generate/documents', timeout=30)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Documents endpoint working")
            print(f"   📄 Found {len(result.get('documents', []))} documents")
        else:
            print(f"   ❌ Documents endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Documents endpoint error: {e}")
    
    # Test 2: Template creation
    print("\n2. Testing template creation...")
    try:
        response = requests.post('http://localhost:8000/api/template/create', 
                               json={'title': 'Frontend Test Template'}, 
                               timeout=10)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Template creation working")
            print(f"   📋 Created template: {result.get('template', {}).get('title', 'Unknown')}")
            template = result.get('template')
        else:
            print(f"   ❌ Template creation failed: {response.status_code}")
            template = None
    except Exception as e:
        print(f"   ❌ Template creation error: {e}")
        template = None
    
    # Test 3: Template editing
    if template:
        print("\n3. Testing template editing...")
        try:
            response = requests.post('http://localhost:8000/api/chat/template',
                                   json={
                                       'instruction': 'Add a new section for methodology',
                                       'template_json': template
                                   },
                                   timeout=120)
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    print(f"   ✅ Template editing working")
                    updated_template = result.get('template')
                    print(f"   📝 Updated template has {len(updated_template.get('sections', []))} sections")
                else:
                    print(f"   ❌ Template editing failed: {result.get('error', 'Unknown error')}")
            else:
                print(f"   ❌ Template editing HTTP error: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Template editing error: {e}")
    
    # Test 4: Content generation
    print("\n4. Testing content generation...")
    try:
        # Get documents first
        docs_response = requests.get('http://localhost:8000/api/generate/documents', timeout=30)
        if docs_response.status_code == 200:
            docs = docs_response.json()
            if docs.get('documents'):
                doc_id = docs['documents'][0]['doc_id']
                print(f"   📄 Using document: {docs['documents'][0]['filename']}")
                
                # Test content generation
                response = requests.post('http://localhost:8000/api/generate/section/test_section',
                                       json={
                                           'section_info': {
                                               'title': 'Test Section',
                                               'requirements': {
                                                   'tone': 'professional',
                                                   'length': 'short',
                                                   'focus': 'testing frontend integration'
                                               }
                                           },
                                           'query': 'test content',
                                           'max_chunks': 2,
                                           'doc_ids': [doc_id]
                                       },
                                       timeout=180)
                
                if response.status_code == 200:
                    result = response.json()
                    if result.get('success'):
                        print(f"   ✅ Content generation working")
                        print(f"   📝 Generated {len(result.get('text', ''))} characters")
                        print(f"   🔗 Used {result.get('chunks_found', 0)} chunks")
                    else:
                        print(f"   ❌ Content generation failed: {result.get('error', 'Unknown error')}")
                else:
                    print(f"   ❌ Content generation HTTP error: {response.status_code}")
            else:
                print(f"   ❌ No documents available for content generation test")
        else:
            print(f"   ❌ Could not get documents for content generation test")
    except Exception as e:
        print(f"   ❌ Content generation error: {e}")
    
    print(f"\n🎯 Frontend Integration Test Complete!")
    print(f"   All endpoints should be working for the frontend to function properly.")

if __name__ == "__main__":
    test_frontend_endpoints()
