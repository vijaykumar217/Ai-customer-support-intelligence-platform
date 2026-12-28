
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    content: str = Field(min_length=1)
    category: str = Field(min_length=2, max_length=100)
    source: str | None = Field(default=None, max_length=255)


class KnowledgeDocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    content: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    source: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None


class KnowledgeDocumentResponse(BaseModel):
    id: int
    title: str
    content: str
    category: str
    source: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
