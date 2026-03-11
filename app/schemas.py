from enum import Enum
from pydantic import BaseModel, Field


class OutputFormat(str, Enum):
    text = "text"
    txt = "txt"
    pdf = "pdf"


class OCREngine(str, Enum):
    auto = "auto"
    tesseract = "tesseract"
    paddle = "paddle"


class ExtractedFields(BaseModel):
    total_amount: str | None = Field(default=None, description="Detected total amount")
    date: str | None = Field(default=None, description="Detected date")
    invoice_number: str | None = Field(default=None, description="Detected invoice or receipt number")


class OCRTextResponse(BaseModel):
    engine_used: str
    text: str
    extracted_fields: ExtractedFields
