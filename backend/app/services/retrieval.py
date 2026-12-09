import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional, Tuple
import json
import os
import pickle

from app.config import settings
from app.core.ingestion import DocumentChunk

class RetrievalService:
    """Handles document indexing and retrieval using FAISS."""
    
    def __init__(self, model_name: str = settings.embedding_model):
        self.model = SentenceTransformer(model_name)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        
        # Initialize FAISS index
        self.index = faiss.IndexFlatIP(self.embedding_dim)  # Inner product for cosine similarity
        self.chunk_metadata: List[Dict[str, Any]] = []
        self.index_file = str(settings.storage_dir / "faiss_index.bin")
        self.metadata_file = str(settings.storage_dir / "chunk_metadata.pkl")
        
        # Load existing index if available
        self._load_index()
    
    def add_chunks(self, chunks: List[DocumentChunk]) -> None:
        """
        Add document chunks to the index.
        
        Args:
            chunks: List of DocumentChunk objects to index
        """
        if not chunks:
            return
        
        # Extract text for embedding
        texts = [chunk.text for chunk in chunks]
        
        # Generate embeddings
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        
        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)
        
        # Add to index
        self.index.add(embeddings)
        
        # Store metadata
        for chunk in chunks:
            self.chunk_metadata.append(chunk.to_dict())
        
        # Save index
        self._save_index()
        
        print(f"Added {len(chunks)} chunks to index. Total chunks: {self.index.ntotal}")
    
    def search(self, query: str, k: int = 10, min_score: float = 0.3) -> List[Dict[str, Any]]:
        """
        Search for relevant chunks.
        
        Args:
            query: Search query
            k: Number of results to return
            min_score: Minimum similarity score threshold
            
        Returns:
            List of relevant chunks with scores
        """
        if self.index.ntotal == 0:
            return []
        
        # Generate query embedding
        query_embedding = self.model.encode([query], convert_to_numpy=True)
        faiss.normalize_L2(query_embedding)
        
        # Search
        scores, indices = self.index.search(query_embedding, min(k, self.index.ntotal))
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if score >= min_score and idx < len(self.chunk_metadata):
                chunk_data = self.chunk_metadata[idx].copy()
                chunk_data['score'] = float(score)
                results.append(chunk_data)
        
        return results
    
    def get_diverse_chunks(self, query: str, k: int = 10, diversity_threshold: float = 0.8, doc_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Get diverse chunks to avoid redundant information.
        
        Args:
            query: Search query
            k: Target number of chunks
            diversity_threshold: Similarity threshold for diversity filtering
            doc_ids: Optional list of document IDs to filter by
            
        Returns:
            List of diverse relevant chunks
        """
        # If query is empty or very short, return random chunks
        if not query or len(query.strip()) < 3:
            if self.index.ntotal == 0:
                return []
            
            # Return random chunks from the index (optionally filtered by doc_ids)
            import random
            available_chunks = self.chunk_metadata
            if doc_ids:
                available_chunks = [chunk for chunk in self.chunk_metadata if chunk['doc_id'] in doc_ids]
            
            if not available_chunks:
                return []
            
            num_chunks = min(k, len(available_chunks))
            return random.sample(available_chunks, num_chunks)
        
        # Get more candidates than needed
        candidates = self.search(query, k * 3)
        
        # Filter by doc_ids if provided
        if doc_ids:
            candidates = [candidate for candidate in candidates if candidate['doc_id'] in doc_ids]
        
        if not candidates:
            # If no candidates found, try with a lower threshold
            candidates = self.search(query, k * 3, min_score=0.1)
            if doc_ids:
                candidates = [candidate for candidate in candidates if candidate['doc_id'] in doc_ids]
            
        if not candidates:
            # If still no candidates, return random chunks from specified docs
            if self.index.ntotal == 0:
                return []
            
            import random
            available_chunks = self.chunk_metadata
            if doc_ids:
                available_chunks = [chunk for chunk in self.chunk_metadata if chunk['doc_id'] in doc_ids]
            
            if not available_chunks:
                return []
            
            num_chunks = min(k, len(available_chunks))
            return random.sample(available_chunks, num_chunks)
        
        # Select diverse chunks
        selected = [candidates[0]]  # Always include the best match
        
        for candidate in candidates[1:]:
            if len(selected) >= k:
                break
            
            # Check if candidate is diverse enough
            is_diverse = True
            candidate_embedding = self.model.encode([candidate['text']], convert_to_numpy=True)
            faiss.normalize_L2(candidate_embedding)
            
            for selected_chunk in selected:
                selected_embedding = self.model.encode([selected_chunk['text']], convert_to_numpy=True)
                faiss.normalize_L2(selected_embedding)
                
                # Calculate similarity
                similarity = np.dot(candidate_embedding[0], selected_embedding[0])
                
                if similarity > diversity_threshold:
                    is_diverse = False
                    break
            
            if is_diverse:
                selected.append(candidate)
        
        return selected
    
    def get_chunks_by_doc_id(self, doc_id: str) -> List[Dict[str, Any]]:
        """Get all chunks for a specific document."""
        return [chunk for chunk in self.chunk_metadata if chunk['doc_id'] == doc_id]
    
    def remove_document(self, doc_id: str) -> None:
        """Remove all chunks for a specific document."""
        # Find indices to remove
        indices_to_remove = []
        for i, chunk in enumerate(self.chunk_metadata):
            if chunk['doc_id'] == doc_id:
                indices_to_remove.append(i)
        
        if not indices_to_remove:
            return
        
        # Rebuild index without removed chunks
        remaining_chunks = []
        for i, chunk in enumerate(self.chunk_metadata):
            if i not in indices_to_remove:
                remaining_chunks.append(chunk)
        
        # Clear current index
        self.index.reset()
        self.chunk_metadata.clear()
        
        # Re-add remaining chunks
        if remaining_chunks:
            texts = [chunk['text'] for chunk in remaining_chunks]
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            faiss.normalize_L2(embeddings)
            self.index.add(embeddings)
            self.chunk_metadata = remaining_chunks
        
        # Save updated index
        self._save_index()
        
        print(f"Removed {len(indices_to_remove)} chunks for document {doc_id}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics."""
        doc_counts = {}
        doc_metadata = {}
        for chunk in self.chunk_metadata:
            doc_id = chunk['doc_id']
            doc_counts[doc_id] = doc_counts.get(doc_id, 0) + 1
            if doc_id not in doc_metadata:
                doc_metadata[doc_id] = {
                    'filename': chunk['metadata'].get('filename', 'Unknown'),
                    'type': chunk['metadata'].get('type', 'unknown'),
                    'chunks': doc_counts[doc_id]
                }
        
        return {
            "total_chunks": self.index.ntotal,
            "documents": len(doc_counts),
            "chunks_per_document": doc_counts,
            "document_metadata": doc_metadata
        }
    
    def get_document_list(self) -> List[Dict[str, Any]]:
        """Get list of available documents with metadata."""
        doc_metadata = {}
        for chunk in self.chunk_metadata:
            doc_id = chunk['doc_id']
            if doc_id not in doc_metadata:
                doc_metadata[doc_id] = {
                    'doc_id': doc_id,
                    'filename': chunk['metadata'].get('filename', 'Unknown'),
                    'type': chunk['metadata'].get('type', 'unknown'),
                    'chunks': 0
                }
            doc_metadata[doc_id]['chunks'] += 1
        
        return list(doc_metadata.values())
    
    def _save_index(self) -> None:
        """Save FAISS index and metadata to disk."""
        try:
            os.makedirs(settings.storage_dir, exist_ok=True)
            
            # Save FAISS index
            faiss.write_index(self.index, self.index_file)
            
            # Save metadata
            with open(self.metadata_file, 'wb') as f:
                pickle.dump(self.chunk_metadata, f)
                
        except Exception as e:
            print(f"Error saving index: {e}")
    
    def _load_index(self) -> None:
        """Load FAISS index and metadata from disk."""
        try:
            if os.path.exists(self.index_file) and os.path.exists(self.metadata_file):
                # Load FAISS index
                self.index = faiss.read_index(self.index_file)
                
                # Load metadata
                with open(self.metadata_file, 'rb') as f:
                    self.chunk_metadata = pickle.load(f)
                
                print(f"Loaded index with {self.index.ntotal} chunks")
            else:
                print("No existing index found, starting fresh")
                
        except Exception as e:
            print(f"Error loading index: {e}")
            # Reset to fresh state
            self.index = faiss.IndexFlatIP(self.embedding_dim)
            self.chunk_metadata = []

class _LazyRetrievalService:
    """Creates the legacy index on first use, so start-up doesn't load a model for unused endpoints."""

    _instance = None

    def __getattr__(self, name):
        if _LazyRetrievalService._instance is None:
            model = settings.embedding_model if settings.embedding_model != "hashing" else "all-MiniLM-L6-v2"
            _LazyRetrievalService._instance = RetrievalService(model)
        return getattr(_LazyRetrievalService._instance, name)


# Global retrieval service instance (legacy endpoints)
retrieval_service = _LazyRetrievalService()
