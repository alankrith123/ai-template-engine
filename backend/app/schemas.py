"""Request and response models for the projects API."""

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

Length = Literal["short", "medium", "long"]
OutputFormat = Literal["docx", "pptx"]

# SQLite drops the timezone; stored values are UTC, so mark them as such for the browser.
UTCDateTime = Annotated[datetime, AfterValidator(lambda d: d if d.tzinfo else d.replace(tzinfo=timezone.utc))]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- sections ----------


class Citation(BaseModel):
    number: int  # the [^n] marker used in the section content
    document_id: str | None = None
    filename: str = ""
    location: str = ""  # "Page 3", "Slide 2", "Sheet: Sales", "00:41-00:55"
    snippet: str = ""
    chunk_id: int | None = None
    score: float | None = None


class SectionBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    tone: str = Field(default="professional", max_length=50)
    length: Length = "medium"
    focus: str = Field(default="", max_length=2000)


class SectionCreate(SectionBase):
    position: int | None = None  # append when omitted


class SectionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    tone: str | None = Field(default=None, max_length=50)
    length: Length | None = None
    focus: str | None = Field(default=None, max_length=2000)
    content: str | None = None  # manual edits to the generated text


class SectionOut(ORMModel, SectionBase):
    id: str
    position: int
    content: str
    citations: list[Citation]
    status: str
    error: str | None
    generated_at: UTCDateTime | None


class SectionOrder(BaseModel):
    section_ids: list[str]


# ---------- documents and exports (filled in later steps) ----------


class DocumentOut(ORMModel):
    id: str
    filename: str
    file_type: str
    size_bytes: int
    status: str
    error: str | None
    chunk_count: int
    created_at: UTCDateTime


class ExportOut(ORMModel):
    id: str
    format: str
    filename: str
    size_bytes: int
    created_at: UTCDateTime


# ---------- projects ----------


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    preset: str = "business_report"


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    tone: str | None = Field(default=None, max_length=50)
    output_formats: list[OutputFormat] | None = None


class ProjectSummary(ORMModel):
    id: str
    name: str
    description: str
    created_at: UTCDateTime
    updated_at: UTCDateTime
    document_count: int
    section_count: int
    generated_count: int


class ProjectOut(ORMModel):
    id: str
    name: str
    description: str
    tone: str
    output_formats: list[str]
    created_at: UTCDateTime
    updated_at: UTCDateTime
    sections: list[SectionOut]
    documents: list[DocumentOut]
    exports: list[ExportOut]


class PresetOut(BaseModel):
    id: str
    name: str
    description: str
    sections: list[SectionBase]
