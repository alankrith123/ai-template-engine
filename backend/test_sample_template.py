 on generimport requests
import time
import json

def get_available_documents():
    """Get list of available documents"""
    print("📄 Getting available documents...")
    try:
        response = requests.get('http://localhost:8000/api/generate/documents', timeout=30)
        if response.status_code == 200:
            result = response.json()
            documents = result.get('documents', [])
            print(f"✓ Found {len(documents)} documents:")
            for i, doc in enumerate(documents):
                print(f"  {i+1}. {doc['filename']} ({doc['type']}, {doc['chunks']} chunks)")
            return documents
        else:
            print(f"❌ Failed to get documents: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Error getting documents: {e}")
        return []

def create_sample_template():
    """Create a sample template with intro, conclusion, and summary sections"""
    print("\n📋 Creating sample template...")
    
    template = {
        "title": "Sample Business Report",
        "sections": [
            {
                "id": "introduction",
                "title": "Introduction",
                "requirements": {
                    "tone": "professional",
                    "length": "medium",
                    "focus": "overview and context of the topic"
                }
            },
            {
                "id": "executive_summary",
                "title": "Executive Summary",
                "requirements": {
                    "tone": "formal",
                    "length": "short",
                    "focus": "key findings and main points"
                }
            },
            {
                "id": "conclusion",
                "title": "Conclusion",
                "requirements": {
                    "tone": "decisive",
                    "length": "medium",
                    "focus": "final thoughts and recommendations"
                }
            }
        ],
        "output_formats": ["docx", "pptx"],
        "metadata": {
            "author": "AI Template Engine",
            "created_date": "2025-01-06",
            "version": "1.0"
        }
    }
    
    print("✓ Sample template created with sections:")
    for section in template['sections']:
        print(f"  - {section['title']} ({section['requirements']['length']}, {section['requirements']['tone']})")
    
    return template

def generate_content_for_section(section, doc_id, section_number, total_sections):
    """Generate content for a specific section"""
    print(f"\n🔄 Generating content for section {section_number}/{total_sections}: {section['title']}")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f'http://localhost:8000/api/generate/section/{section["id"]}',
            json={
                'section_info': section,
                'query': f"{section['title']} {section['requirements']['focus']}",
                'max_chunks': 3,
                'doc_ids': [doc_id]
            },
            timeout=180  # 3 minutes timeout
        )
        
        end_time = time.time()
        duration = end_time - start_time
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                text = result.get('text', '')
                chunks_found = result.get('chunks_found', 0)
                citations = result.get('citations', [])
                
                print(f"✓ Generated in {duration:.2f} seconds")
                print(f"✓ Text length: {len(text)} characters")
                print(f"✓ Chunks used: {chunks_found}")
                print(f"✓ Citations: {len(citations)}")
                
                return {
                    'success': True,
                    'text': text,
                    'chunks_found': chunks_found,
                    'citations': citations,
                    'duration': duration
                }
            else:
                print(f"❌ Generation failed: {result.get('error', 'Unknown error')}")
                return {'success': False, 'error': result.get('error', 'Unknown error')}
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            return {'success': False, 'error': f'HTTP {response.status_code}'}
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        return {'success': False, 'error': str(e)}

def display_generated_content(section_title, result):
    """Display the generated content in a formatted way"""
    if not result.get('success'):
        print(f"❌ Failed to generate content for {section_title}")
        return
    
    print(f"\n📝 Generated Content for '{section_title}':")
    print("=" * 80)
    print(result['text'])
    print("=" * 80)
    
    if result.get('citations'):
        print(f"\n📚 Citations ({len(result['citations'])}):")
        for i, citation in enumerate(result['citations'], 1):
            print(f"  [{i}] {citation.get('metadata', {}).get('filename', 'Unknown')} - Page {citation.get('page_info', '?')}")

def main():
    print("🚀 AI Template Engine - Sample Template Test")
    print("=" * 60)
    
    # Step 1: Get available documents
    documents = get_available_documents()
    if not documents:
        print("❌ No documents available. Please upload some documents first.")
        return
    
    # Step 2: Select the first PDF document
    pdf_docs = [doc for doc in documents if doc['type'] == 'pdf']
    if not pdf_docs:
        print("❌ No PDF documents found.")
        return
    
    selected_doc = pdf_docs[0]  # Use the first PDF
    print(f"\n📄 Selected document: {selected_doc['filename']}")
    print(f"   Document ID: {selected_doc['doc_id']}")
    print(f"   Chunks available: {selected_doc['chunks']}")
    
    # Step 3: Create sample template
    template = create_sample_template()
    
    # Step 4: Generate content for each section
    print(f"\n🎯 Generating content using Mistral AI...")
    print(f"   Using document: {selected_doc['filename']}")
    print(f"   Template: {template['title']}")
    
    results = {}
    total_duration = 0
    
    for i, section in enumerate(template['sections'], 1):
        result = generate_content_for_section(
            section, 
            selected_doc['doc_id'], 
            i, 
            len(template['sections'])
        )
        
        results[section['id']] = result
        
        if result.get('success'):
            total_duration += result.get('duration', 0)
            display_generated_content(section['title'], result)
        else:
            print(f"❌ Failed to generate content for {section['title']}")
    
    # Step 5: Summary
    print(f"\n📊 Generation Summary:")
    print("=" * 60)
    successful_sections = sum(1 for r in results.values() if r.get('success'))
    print(f"✓ Successful sections: {successful_sections}/{len(template['sections'])}")
    print(f"✓ Total generation time: {total_duration:.2f} seconds")
    print(f"✓ Average time per section: {total_duration/len(template['sections']):.2f} seconds")
    
    if successful_sections == len(template['sections']):
        print(f"\n🎉 All sections generated successfully!")
        print(f"📄 Document used: {selected_doc['filename']}")
        print(f"🤖 AI Model: Mistral (via Ollama)")
        print(f"📋 Template: {template['title']}")
    else:
        print(f"\n⚠️  Some sections failed to generate. Check the errors above.")

if __name__ == "__main__":
    main()
