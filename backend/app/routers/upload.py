from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from typing import List
import os

from app.utils.file_utils import save_uploaded_file, get_file_type
from app.services.ingestion import ingestion_service
from app.services.retrieval import retrieval_service

router = APIRouter()

@router.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """
    Upload and process files for document ingestion.
    
    Accepts multiple files and processes them based on their type.
    Returns information about processed files and extracted chunks.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    results = []
    total_chunks = 0
    
    for file in files:
        try:
            # Read file content
            file_content = await file.read()
            
            if not file_content:
                results.append({
                    "filename": file.filename,
                    "status": "error",
                    "error": "Empty file",
                    "chunks": 0
                })
                continue
            
            # Save file to storage
            file_id, file_path = save_uploaded_file(file_content, file.filename)
            
            # Determine file type
            file_type = get_file_type(file.filename)
            
            if file_type == 'unknown':
                results.append({
                    "filename": file.filename,
                    "file_id": file_id,
                    "status": "error",
                    "error": "Unsupported file type",
                    "chunks": 0
                })
                continue
            
            # Process file through ingestion pipeline
            chunks = ingestion_service.ingest_file(
                file_path=file_path,
                file_id=file_id,
                filename=file.filename,
                file_type=file_type
            )
            
            if chunks:
                # Add chunks to retrieval index
                retrieval_service.add_chunks(chunks)
                
                results.append({
                    "filename": file.filename,
                    "file_id": file_id,
                    "file_type": file_type,
                    "status": "success",
                    "chunks": len(chunks),
                    "file_path": file_path
                })
                
                total_chunks += len(chunks)
            else:
                results.append({
                    "filename": file.filename,
                    "file_id": file_id,
                    "file_type": file_type,
                    "status": "warning",
                    "error": "No content extracted",
                    "chunks": 0
                })
        
        except Exception as e:
            results.append({
                "filename": file.filename,
                "status": "error",
                "error": str(e),
                "chunks": 0
            })
    
    # Get updated index statistics
    stats = retrieval_service.get_stats()
    
    return JSONResponse(content={
        "message": f"Processed {len(files)} files",
        "results": results,
        "total_chunks_added": total_chunks,
        "index_stats": stats
    })

@router.get("/upload/stats")
async def get_upload_stats():
    """Get statistics about uploaded documents and indexed chunks."""
    stats = retrieval_service.get_stats()
    
    return JSONResponse(content={
        "index_stats": stats,
        "storage_info": {
            "uploads_dir": "storage/uploads",
            "exports_dir": "storage/exports"
        }
    })

@router.delete("/upload/{file_id}")
async def delete_uploaded_file(file_id: str):
    """
    Delete an uploaded file and remove its chunks from the index.
    
    Args:
        file_id: The unique identifier of the file to delete
    """
    try:
        # Remove chunks from index
        retrieval_service.remove_document(file_id)
        
        # TODO: Remove physical file from storage
        # This would require tracking file paths by file_id
        
        return JSONResponse(content={
            "message": f"File {file_id} deleted successfully",
            "index_stats": retrieval_service.get_stats()
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting file: {str(e)}")

@router.get("/upload/search")
async def search_chunks(query: str, limit: int = 10):
    """
    Search for relevant chunks in the indexed documents.
    
    Args:
        query: Search query string
        limit: Maximum number of results to return
    """
    if not query or not query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    try:
        results = retrieval_service.search(query.strip(), k=limit)
        
        return JSONResponse(content={
            "query": query,
            "results": results,
            "total_found": len(results)
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")
