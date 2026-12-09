import os
import requests
from app.services.retrieval import retrieval_service

def remove_karthik_document():
    print("Removing karthik resume document...")
    
    # The document ID we want to remove
    doc_id = "c74c9de4-ea81-4142-9f27-7f87dbb02424"
    
    try:
        # Remove from retrieval service (FAISS index)
        print("Removing from FAISS index...")
        retrieval_service.remove_document(doc_id)
        print("✓ Removed from FAISS index")
        
        # Remove the physical file
        file_path = f"storage/uploads/{doc_id}.pdf"
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"✓ Removed file: {file_path}")
        else:
            print(f"File not found: {file_path}")
        
        # Check remaining documents
        stats = retrieval_service.get_stats()
        print(f"\nRemaining documents: {len(stats['chunks_per_document'])}")
        print("Remaining documents:")
        for doc_id, chunks in stats['chunks_per_document'].items():
            print(f"  - {doc_id}: {chunks} chunks")
        
    except Exception as e:
        print(f"Error removing document: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    remove_karthik_document()
