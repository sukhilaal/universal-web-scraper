from __future__ import annotations
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, HttpUrl, Field
from datetime import datetime

class ScrapeRequest(BaseModel):
    url: HttpUrl

class Meta(BaseModel):
    title: Optional[str] = ""
    description: Optional[str] = ""
    language: Optional[str] = "en"
    canonical: Optional[str] = None

class Link(BaseModel):
    text: str
    href: str

class Image(BaseModel):
    src: str
    alt: str

class SectionContent(BaseModel):
    headings: List[str] = Field(default_factory=list)
    text: str = ""
    links: List[Link] = Field(default_factory=list)
    images: List[Image] = Field(default_factory=list)
    lists: List[List[str]] = Field(default_factory=list)
    tables: List[Any] = Field(default_factory=list)

class Section(BaseModel):
    id: str
    type: str = "unknown"
    label: str
    sourceUrl: str
    content: SectionContent
    rawHtml: str
    truncated: bool = False

class InteractionData(BaseModel):
    clicks: List[str] = []
    scrolls: int = 0
    pages: List[str] = []

class ScrapeError(BaseModel):
    message: str
    phase: str

class ScrapeResult(BaseModel):
    url: str
    scrapedAt: str
    meta: Meta
    sections: List[Section]
    interactions: InteractionData
    errors: List[ScrapeError] = []

class ScrapeResponse(BaseModel):
    result: ScrapeResult
