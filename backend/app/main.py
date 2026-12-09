from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import documents, exports, generation, projects
from app.config import settings
from app.core.indexing import fail_interrupted_documents, reset_interrupted_sections
from app.db import init_db
from app.routers import export, generate, template, upload


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    fail_interrupted_documents()
    reset_interrupted_sections()
    yield


app = FastAPI(
    title=settings.app_name,
    description="AI-powered document generation with citations",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Storage folders for uploads and exports. Files are served only through the API
# (export downloads), never as a public static folder.
settings.uploads_dir.mkdir(parents=True, exist_ok=True)
settings.exports_dir.mkdir(parents=True, exist_ok=True)

app.include_router(projects.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(generation.router, prefix="/api")
app.include_router(exports.router, prefix="/api")

# Original hackathon endpoints (single shared workspace). Kept until the new UI replaces them.
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(template.router, prefix="/api", tags=["template"])
app.include_router(generate.router, prefix="/api", tags=["generate"])
app.include_router(export.router, prefix="/api", tags=["export"])


@app.get("/")
async def root():
    return {"message": f"{settings.app_name} API", "version": app.version}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
