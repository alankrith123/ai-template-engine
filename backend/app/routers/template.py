from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional

from app.services.template_editor import template_editor_service

router = APIRouter()

class TemplateEditRequest(BaseModel):
    instruction: str
    template_json: Dict[str, Any]

class TemplateCreateRequest(BaseModel):
    title: Optional[str] = "Business Document"

@router.post("/chat/template")
async def edit_template(request: TemplateEditRequest):
    """
    Edit a template based on user instruction.
    
    Accepts an instruction and current template JSON, returns updated template.
    """
    if not request.instruction or not request.instruction.strip():
        raise HTTPException(status_code=400, detail="Instruction cannot be empty")
    
    if not request.template_json:
        raise HTTPException(status_code=400, detail="Template JSON cannot be empty")
    
    try:
        # Validate the input template
        validated_template = template_editor_service.validate_template(request.template_json)
        
        # Edit the template
        result = template_editor_service.edit_template(
            instruction=request.instruction.strip(),
            template_json=validated_template
        )
        
        if result["success"]:
            # Validate the output template
            final_template = template_editor_service.validate_template(result["template"])
            
            return JSONResponse(content={
                "success": True,
                "template": final_template,
                "instruction": request.instruction,
                "message": "Template updated successfully"
            })
        else:
            return JSONResponse(content={
                "success": False,
                "template": validated_template,  # Return original template
                "error": result.get("error", "Unknown error occurred"),
                "instruction": request.instruction
            }, status_code=500)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Template editing error: {str(e)}")

@router.post("/template/create")
async def create_default_template(request: TemplateCreateRequest):
    """
    Create a default template structure.
    
    Args:
        title: Optional title for the document
    """
    try:
        template = template_editor_service.create_default_template(
            title=request.title or "Business Document"
        )
        
        return JSONResponse(content={
            "success": True,
            "template": template,
            "message": "Default template created successfully"
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Template creation error: {str(e)}")

@router.post("/template/validate")
async def validate_template(template_json: Dict[str, Any]):
    """
    Validate and fix a template structure.
    
    Args:
        template_json: Template structure to validate
    """
    try:
        validated_template = template_editor_service.validate_template(template_json)
        
        return JSONResponse(content={
            "success": True,
            "template": validated_template,
            "message": "Template validated successfully"
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Template validation error: {str(e)}")

@router.get("/template/example")
async def get_example_template():
    """
    Get an example template structure for reference.
    """
    try:
        example_template = template_editor_service.create_default_template("Example Business Report")
        
        # Add more detailed example
        example_template["sections"].extend([
            {
                "id": "market_analysis",
                "title": "Market Analysis",
                "requirements": {
                    "tone": "analytical",
                    "length": "long",
                    "focus": "market trends, competition, and opportunities"
                }
            },
            {
                "id": "financial_overview",
                "title": "Financial Overview",
                "requirements": {
                    "tone": "factual",
                    "length": "medium",
                    "focus": "key financial metrics and performance indicators"
                }
            }
        ])
        
        return JSONResponse(content={
            "success": True,
            "template": example_template,
            "message": "Example template generated"
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Example generation error: {str(e)}")

@router.get("/template/health")
async def check_template_service_health():
    """
    Check if the template editing service is healthy and connected to Ollama.
    """
    try:
        is_connected = template_editor_service.check_ollama_connection()
        
        return JSONResponse(content={
            "service": "template_editor",
            "ollama_connected": is_connected,
            "model": template_editor_service.model_name,
            "status": "healthy" if is_connected else "degraded",
            "message": "Connected to Ollama/Mistral" if is_connected else "Ollama/Mistral not available"
        })
    
    except Exception as e:
        return JSONResponse(content={
            "service": "template_editor",
            "ollama_connected": False,
            "status": "unhealthy",
            "error": str(e)
        }, status_code=503)
