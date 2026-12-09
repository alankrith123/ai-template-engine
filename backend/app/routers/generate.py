from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional, List

from app.services.writer import writer_service
from app.services.retrieval import retrieval_service
from app.utils.citations import citation_manager

router = APIRouter()

class GenerateRequest(BaseModel):
    section_info: Dict[str, Any]
    query: Optional[str] = None
    max_chunks: Optional[int] = 5
    context: Optional[str] = ""
    doc_ids: Optional[List[str]] = None  # List of document IDs to use for generation

@router.post("/generate/section/{section_id}")
async def generate_section(section_id: str, request: GenerateRequest):
    """
    Generate content for a specific section using retrieved chunks.
    
    Args:
        section_id: Unique identifier for the section
        request: Generation request with section info and parameters
    """
    try:
        print(f"DEBUG: Received request for section_id: {section_id}")
        print(f"DEBUG: Request data: {request.dict()}")
        
        section_info = request.section_info
        
        # Validate section info
        if not section_info.get('title'):
            raise HTTPException(status_code=400, detail="Section title is required")
        
        # Generate query for retrieval if not provided
        query = request.query
        if not query:
            title = section_info.get('title', '')
            focus = section_info.get('requirements', {}).get('focus', '')
            query = f"{title} {focus}".strip()
        
        if not query:
            raise HTTPException(status_code=400, detail="Query or section focus is required")
        
        # Retrieve relevant chunks (optionally filtered by document IDs)
        relevant_chunks = retrieval_service.get_diverse_chunks(
            query=query,
            k=request.max_chunks or 5,
            doc_ids=request.doc_ids
        )
        
        if not relevant_chunks:
            return JSONResponse(content={
                "success": False,
                "section_id": section_id,
                "error": "No relevant content found for this section",
                "text": "",
                "citations": [],
                "chunks_found": 0
            })
        
        # Generate content using writer service
        result = writer_service.generate_section(
            section_info=section_info,
            relevant_chunks=relevant_chunks,
            context=request.context or ""
        )
        
        if result["success"]:
            # Resolve citations in the generated text
            citations = result.get("citations", [])
            resolved_text = citation_manager.resolve_citations_in_text(
                result["text"], 
                citations
            )
            
            return JSONResponse(content={
                "success": True,
                "section_id": section_id,
                "text": resolved_text,
                "original_text": result["text"],
                "citations": citations,
                "chunks_found": len(relevant_chunks),
                "chunks_used": result.get("chunks_used", 0),
                "plan": result.get("plan", {}),
                "query_used": query
            })
        else:
            return JSONResponse(content={
                "success": False,
                "section_id": section_id,
                "error": result.get("error", "Generation failed"),
                "text": "",
                "citations": [],
                "chunks_found": len(relevant_chunks)
            }, status_code=500)
    
    except Exception as e:
        print(f"ERROR in generate_section: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Section generation error: {str(e)}")

@router.post("/generate/batch")
async def generate_multiple_sections(sections: List[Dict[str, Any]]):
    """
    Generate content for multiple sections in batch.
    
    Args:
        sections: List of section configurations
    """
    try:
        results = {}
        
        for section_config in sections:
            section_id = section_config.get('id')
            if not section_id:
                continue
            
            # Generate each section
            request = GenerateRequest(
                section_info=section_config,
                query=section_config.get('query'),
                max_chunks=section_config.get('max_chunks', 10),
                context=section_config.get('context', '')
            )
            
            try:
                # Use the same logic as generate_section
                section_info = request.section_info
                
                # Generate query for retrieval if not provided
                query = request.query
                if not query:
                    title = section_info.get('title', '')
                    focus = section_info.get('requirements', {}).get('focus', '')
                    query = f"{title} {focus}".strip()
                
                if query:
                    # Retrieve relevant chunks (optionally filtered by document IDs)
                    relevant_chunks = retrieval_service.get_diverse_chunks(
                        query=query,
                        k=request.max_chunks or 5,
                        doc_ids=request.doc_ids
                    )
                    
                    if relevant_chunks:
                        # Generate content
                        result = writer_service.generate_section(
                            section_info=section_info,
                            relevant_chunks=relevant_chunks,
                            context=request.context or ""
                        )
                        
                        if result["success"]:
                            # Resolve citations
                            citations = result.get("citations", [])
                            resolved_text = citation_manager.resolve_citations_in_text(
                                result["text"], 
                                citations
                            )
                            
                            results[section_id] = {
                                "success": True,
                                "text": resolved_text,
                                "citations": citations,
                                "chunks_found": len(relevant_chunks),
                                "plan": result.get("plan", {})
                            }
                        else:
                            results[section_id] = {
                                "success": False,
                                "error": result.get("error", "Generation failed"),
                                "text": "",
                                "citations": []
                            }
                    else:
                        results[section_id] = {
                            "success": False,
                            "error": "No relevant content found",
                            "text": "",
                            "citations": []
                        }
                else:
                    results[section_id] = {
                        "success": False,
                        "error": "No query or focus provided",
                        "text": "",
                        "citations": []
                    }
            
            except Exception as e:
                results[section_id] = {
                    "success": False,
                    "error": str(e),
                    "text": "",
                    "citations": []
                }
        
        return JSONResponse(content={
            "success": True,
            "results": results,
            "sections_processed": len(results)
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch generation error: {str(e)}")

@router.get("/generate/references")
async def get_references():
    """
    Get the current references section based on used citations.
    """
    try:
        references = citation_manager.generate_references_section()
        
        return JSONResponse(content={
            "success": True,
            "references": references,
            "citation_count": citation_manager.citation_counter
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"References generation error: {str(e)}")

@router.post("/generate/reset")
async def reset_citations():
    """
    Reset the citation manager (useful for starting a new document).
    """
    try:
        citation_manager.reset()
        
        return JSONResponse(content={
            "success": True,
            "message": "Citations reset successfully"
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Citation reset error: {str(e)}")

@router.get("/generate/documents")
async def get_available_documents():
    """
    Get list of available documents for content generation.
    """
    try:
        # Add a small delay to allow model loading if needed
        import asyncio
        await asyncio.sleep(0.1)
        
        documents = retrieval_service.get_document_list()
        
        return JSONResponse(content={
            "success": True,
            "documents": documents,
            "total_documents": len(documents)
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving documents: {str(e)}")

@router.get("/generate/health")
async def check_generate_service_health():
    """
    Check if the generation service is healthy and connected to Ollama.
    """
    try:
        is_connected = writer_service.check_ollama_connection()
        index_stats = retrieval_service.get_stats()
        
        return JSONResponse(content={
            "service": "writer",
            "ollama_connected": is_connected,
            "model": writer_service.model_name,
            "status": "healthy" if is_connected else "degraded",
            "message": "Connected to Ollama" if is_connected else "Ollama model not available",
            "index_stats": index_stats,
            "citations_count": citation_manager.citation_counter
        })
    
    except Exception as e:
        return JSONResponse(content={
            "service": "writer",
            "ollama_connected": False,
            "status": "unhealthy",
            "error": str(e)
        }, status_code=503)
