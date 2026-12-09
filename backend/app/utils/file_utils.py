import os
import uuid
import hashlib
from typing import BinaryIO, Tuple
from pathlib import Path

from app.config import settings

def generate_file_id() -> str:
    """Generate a unique file ID."""
    return str(uuid.uuid4())

def get_file_hash(file_content: bytes) -> str:
    """Generate SHA256 hash of file content."""
    return hashlib.sha256(file_content).hexdigest()

def save_uploaded_file(file_content: bytes, filename: str) -> Tuple[str, str]:
    """
    Save uploaded file to storage and return file_id and file_path.
    
    Args:
        file_content: Binary content of the file
        filename: Original filename
        
    Returns:
        Tuple of (file_id, file_path)
    """
    file_id = generate_file_id()
    file_extension = Path(filename).suffix
    safe_filename = f"{file_id}{file_extension}"
    file_path = str(settings.uploads_dir / safe_filename)
    
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    with open(file_path, "wb") as f:
        f.write(file_content)
    
    return file_id, file_path

def get_file_type(filename: str) -> str:
    """Determine file type based on extension."""
    extension = Path(filename).suffix.lower()
    
    type_mapping = {
        '.pdf': 'pdf',
        '.pptx': 'pptx',
        '.ppt': 'pptx',
        '.xlsx': 'excel',
        '.xls': 'excel',
        '.csv': 'excel',
        '.jpg': 'image',
        '.jpeg': 'image',
        '.png': 'image',
        '.gif': 'image',
        '.bmp': 'image',
        '.mp4': 'video',
        '.avi': 'video',
        '.mov': 'video',
        '.mp3': 'audio',
        '.wav': 'audio',
        '.m4a': 'audio',
        '.txt': 'text',
        '.docx': 'docx',
        '.doc': 'docx'
    }
    
    return type_mapping.get(extension, 'unknown')

def ensure_directory(directory: str) -> None:
    """Ensure directory exists."""
    os.makedirs(directory, exist_ok=True)
