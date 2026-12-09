from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.routers import upload, template, generate, export

app = FastAPI(
    title="AI Template Engine",
    description="AI-powered document generation with citations",
    version="1.0.0"
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create storage directory
os.makedirs("storage", exist_ok=True)
os.makedirs("storage/uploads", exist_ok=True)
os.makedirs("storage/exports", exist_ok=True)

# Mount static files
app.mount("/storage", StaticFiles(directory="storage"), name="storage")

# Include routers
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(template.router, prefix="/api", tags=["template"])
app.include_router(generate.router, prefix="/api", tags=["generate"])
app.include_router(export.router, prefix="/api", tags=["export"])

@app.get("/")
async def root():
    return {"message": "AI Template Engine API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
