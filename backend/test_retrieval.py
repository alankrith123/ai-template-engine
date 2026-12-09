from app.services.retrieval import retrieval_service

print("Testing retrieval service...")
try:
    stats = retrieval_service.get_stats()
    print(f'Total chunks: {stats["total_chunks"]}')
    print(f'Documents: {len(stats["chunks_per_document"])}')
    
    docs = retrieval_service.get_document_list()
    print(f'Document list length: {len(docs)}')
    
    if docs:
        print("First document:")
        print(f"  ID: {docs[0]['doc_id']}")
        print(f"  Filename: {docs[0]['filename']}")
        print(f"  Type: {docs[0]['type']}")
        print(f"  Chunks: {docs[0]['chunks']}")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
