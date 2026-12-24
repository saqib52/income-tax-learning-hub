"""Structured Pydantic models for legal documents and extraction reports."""

from tax_lab.models.legal import (
    DocumentSource,
    DocumentType,
    ExtractedPage,
    ExtractedTable,
    ExtractionQualityReport,
    LegalUnit,
    LegalUnitType,
    ProcessedDocument,
)

__all__ = [
    "DocumentSource",
    "DocumentType",
    "ExtractedPage",
    "ExtractedTable",
    "ExtractionQualityReport",
    "LegalUnit",
    "LegalUnitType",
    "ProcessedDocument",
]
