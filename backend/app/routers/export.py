from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import os

from app.config import settings

from app.utils.docx_exporter import DocxExporter
from app.utils.pptx_exporter import PptxExporter
from app.utils.citations import citation_manager

router = APIRouter()

class ExportRequest(BaseModel):
    template_data: Dict[str, Any]
    sections_content: Dict[str, Dict[str, Any]]
    format: str  # 'docx' or 'pptx'
    include_references: Optional[bool] = True

@router.post("/export/docx")
async def export_to_docx(request: ExportRequest):
    """
    Export generated content to DOCX format.
    
    Args:
        request: Export request with template data and generated content
    """
    try:
        # Validate request
        if not request.template_data:
            raise HTTPException(status_code=400, detail="Template data is required")
        
        if not request.sections_content:
            raise HTTPException(status_code=400, detail="Sections content is required")
        
        # Get references if requested
        references = ""
        if request.include_references:
            references = citation_manager.generate_references_section()
        
        # Create DOCX exporter and generate document
        exporter = DocxExporter()
        file_path = exporter.create_document(
            template_data=request.template_data,
            sections_content=request.sections_content,
            references=references
        )
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=500, detail="Failed to create document")
        
        # Return file download link
        filename = os.path.basename(file_path)
        download_url = f"/storage/exports/{filename}"
        
        return JSONResponse(content={
            "success": True,
            "format": "docx",
            "file_path": file_path,
            "download_url": download_url,
            "filename": filename,
            "message": "DOCX document created successfully"
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DOCX export error: {str(e)}")

@router.post("/export/pptx")
async def export_to_pptx(request: ExportRequest):
    """
    Export generated content to PPTX format.
    
    Args:
        request: Export request with template data and generated content
    """
    try:
        # Validate request
        if not request.template_data:
            raise HTTPException(status_code=400, detail="Template data is required")
        
        if not request.sections_content:
            raise HTTPException(status_code=400, detail="Sections content is required")
        
        # Get references if requested
        references = ""
        if request.include_references:
            references = citation_manager.generate_references_section()
        
        # Create PPTX exporter and generate presentation
        exporter = PptxExporter()
        file_path = exporter.create_presentation(
            template_data=request.template_data,
            sections_content=request.sections_content,
            references=references
        )
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=500, detail="Failed to create presentation")
        
        # Return file download link
        filename = os.path.basename(file_path)
        download_url = f"/storage/exports/{filename}"
        
        return JSONResponse(content={
            "success": True,
            "format": "pptx",
            "file_path": file_path,
            "download_url": download_url,
            "filename": filename,
            "message": "PPTX presentation created successfully"
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PPTX export error: {str(e)}")

@router.post("/export/both")
async def export_to_both_formats(
    template_data: Dict[str, Any],
    sections_content: Dict[str, Dict[str, Any]],
    include_references: Optional[bool] = True
):
    """
    Export generated content to both DOCX and PPTX formats.
    
    Args:
        template_data: Template configuration
        sections_content: Generated content for each section
        include_references: Whether to include references section
    """
    try:
        # Validate inputs
        if not template_data:
            raise HTTPException(status_code=400, detail="Template data is required")
        
        if not sections_content:
            raise HTTPException(status_code=400, detail="Sections content is required")
        
        # Get references if requested
        references = ""
        if include_references:
            references = citation_manager.generate_references_section()
        
        results = {}
        
        # Export to DOCX
        try:
            docx_exporter = DocxExporter()
            docx_path = docx_exporter.create_document(
                template_data=template_data,
                sections_content=sections_content,
                references=references
            )
            
            docx_filename = os.path.basename(docx_path)
            results["docx"] = {
                "success": True,
                "file_path": docx_path,
                "download_url": f"/storage/exports/{docx_filename}",
                "filename": docx_filename
            }
        except Exception as e:
            results["docx"] = {
                "success": False,
                "error": str(e)
            }
        
        # Export to PPTX
        try:
            pptx_exporter = PptxExporter()
            pptx_path = pptx_exporter.create_presentation(
                template_data=template_data,
                sections_content=sections_content,
                references=references
            )
            
            pptx_filename = os.path.basename(pptx_path)
            results["pptx"] = {
                "success": True,
                "file_path": pptx_path,
                "download_url": f"/storage/exports/{pptx_filename}",
                "filename": pptx_filename
            }
        except Exception as e:
            results["pptx"] = {
                "success": False,
                "error": str(e)
            }
        
        # Check if at least one export succeeded
        success_count = sum(1 for result in results.values() if result.get("success"))
        
        return JSONResponse(content={
            "success": success_count > 0,
            "results": results,
            "exports_completed": success_count,
            "message": f"Export completed: {success_count}/2 formats successful"
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch export error: {str(e)}")

@router.get("/export/download/{filename}")
async def download_file(filename: str):
    """
    Download an exported file.
    
    Args:
        filename: Name of the file to download
    """
    try:
        file_path = str(settings.exports_dir / filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="File not found")
        
        # Determine media type based on extension
        if filename.endswith('.docx'):
            media_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        elif filename.endswith('.pptx'):
            media_type = 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
        else:
            media_type = 'application/octet-stream'
        
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type=media_type
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Download error: {str(e)}")

@router.get("/export/list")
async def list_exported_files():
    """
    List all exported files in the exports directory.
    """
    try:
        exports_dir = str(settings.exports_dir)
        
        if not os.path.exists(exports_dir):
            return JSONResponse(content={
                "success": True,
                "files": [],
                "message": "No exports directory found"
            })
        
        files = []
        for filename in os.listdir(exports_dir):
            file_path = os.path.join(exports_dir, filename)
            if os.path.isfile(file_path):
                file_stats = os.stat(file_path)
                files.append({
                    "filename": filename,
                    "size": file_stats.st_size,
                    "created": file_stats.st_ctime,
                    "download_url": f"/storage/exports/{filename}"
                })
        
        # Sort by creation time (newest first)
        files.sort(key=lambda x: x["created"], reverse=True)
        
        return JSONResponse(content={
            "success": True,
            "files": files,
            "total_files": len(files)
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File listing error: {str(e)}")

@router.delete("/export/{filename}")
async def delete_exported_file(filename: str):
    """
    Delete an exported file.
    
    Args:
        filename: Name of the file to delete
    """
    try:
        file_path = str(settings.exports_dir / filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="File not found")
        
        os.remove(file_path)
        
        return JSONResponse(content={
            "success": True,
            "message": f"File {filename} deleted successfully"
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File deletion error: {str(e)}")
