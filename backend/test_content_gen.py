import requests
import json
from app.services.retrieval import retrieval_service
from app.services.writer import writer_service

def test_retrieval():
    print("Testing retrieval service...")
    try:
        chunks = retrieval_service.get_diverse_chunks("test content", k=3)
        print(f"Retrieved {len(chunks)} chunks")
        for i, chunk in enumerate(chunks):
            print(f"Chunk {i+1}: {len(chunk['text'])} chars")
            print(f"Text preview: {chunk['text'][:100]}...")
        return chunks
    except Exception as e:
        print(f"Retrieval error: {e}")
        return []

def test_writer_direct():
    print("\nTesting writer service directly...")
    try:
        chunks = retrieval_service.get_diverse_chunks("test content", k=2)
        if not chunks:
            print("No chunks found")
            return
        
        section_info = {
            'title': 'Test Section',
            'requirements': {
                'tone': 'professional',
                'length': 'short',
                'focus': 'testing'
            }
        }
        
        result = writer_service.generate_section(
            section_info=section_info,
            relevant_chunks=chunks,
            context=""
        )
        
        print(f"Generation result: {result}")
        
    except Exception as e:
        print(f"Writer error: {e}")

def test_simple_generation():
    print("\nTesting simple generation with minimal context...")
    try:
        # Create minimal chunks
        minimal_chunks = [
            {
                'text': 'This is a test document about business analysis.',
                'doc_id': 'test_doc',
                'metadata': {
                    'type': 'pdf',
                    'filename': 'test.pdf',
                    'page': 1
                }
            }
        ]
        
        section_info = {
            'title': 'Test Section',
            'requirements': {
                'tone': 'professional',
                'length': 'short',
                'focus': 'testing'
            }
        }
        
        result = writer_service.generate_section(
            section_info=section_info,
            relevant_chunks=minimal_chunks,
            context=""
        )
        
        print(f"Simple generation result: {result}")
        
    except Exception as e:
        print(f"Simple generation error: {e}")

if __name__ == "__main__":
    test_retrieval()
    test_writer_direct()
    test_simple_generation()
