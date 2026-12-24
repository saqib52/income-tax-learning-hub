"""PDF text extraction using PyMuPDF with scanned-page detection and OCR fallback."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Optional

import pymupdf  # PyMuPDF

from tax_lab.config import (
    DEFAULT_OCR_DPI,
    DEFAULT_OCR_LANG,
    MIN_TEXT_CHARS_FOR_NON_SCANNED,
)
from tax_lab.models.legal import DocumentSource, DocumentType, ExtractedPage

try:
    import pytesseract
    from PIL import Image

    _OCR_AVAILABLE = True
except ImportError:
    pytesseract = None  # type: ignore[assignment]
    Image = None  # type: ignore[assignment]
    _OCR_AVAILABLE = False


def compute_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with file_path.open("rb") as f:
        while chunk := f.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def infer_document_metadata(file_path: Path) -> tuple[str, str, DocumentType, Optional[str], bool]:
    """Infer source_id, title, DocumentType, tax_year, and statutory flag from filename."""
    name = file_path.name
    lower = name.lower()

    # Detect tax year if embedded in filename (e.g., TY-2027, 2026)
    ty_match = re.search(r"ty[-_ ]?(20\d{2})", lower)
    tax_year = f"TY-{ty_match.group(1)}" if ty_match else None

    if "ordinance" in lower or "ordinanace" in lower:
        return (
            "ito-2001",
            "Income Tax Ordinance, 2001",
            DocumentType.ORDINANCE,
            tax_year,
            True,
        )
    if "rules" in lower:
        return (
            "itr-2002",
            "Income Tax Rules, 2002",
            DocumentType.RULES,
            tax_year,
            True,
        )
    if "withholding" in lower or "kpmg" in lower or "wht" in lower:
        slug = f"wht-card-{tax_year.lower()}" if tax_year else "wht-card"
        title = (
            f"Withholding Tax Collection & Deduction Card ({tax_year})"
            if tax_year
            else "Withholding Tax Card"
        )
        return (slug, title, DocumentType.KPMG_CARD, tax_year, False)
    if "finance" in lower and "act" in lower:
        yr_match = re.search(r"(20\d{2})", lower)
        yr = yr_match.group(1) if yr_match else "unknown"
        return (
            f"finance-act-{yr}",
            f"Finance Act {yr}",
            DocumentType.FINANCE_ACT,
            tax_year or (f"TY-{yr}" if yr != "unknown" else None),
            True,
        )

    slug = re.sub(r"[^a-z0-9]+", "-", file_path.stem.lower()).strip("-")[:48] or "doc"
    return (slug, file_path.stem, DocumentType.OTHER, tax_year, False)


def build_document_source(
    file_path: Path,
    *,
    source_id: Optional[str] = None,
    title: Optional[str] = None,
    document_type: Optional[DocumentType] = None,
    tax_year: Optional[str] = None,
    version: Optional[str] = None,
    is_statutory_law: Optional[bool] = None,
) -> DocumentSource:
    """Create a DocumentSource metadata record from a PDF file."""
    inferred_id, inferred_title, inferred_type, inferred_ty, inferred_stat = (
        infer_document_metadata(file_path)
    )
    stat = file_path.stat()
    with pymupdf.open(file_path) as doc:
        total_pages = len(doc)

    return DocumentSource(
        source_id=source_id or inferred_id,
        title=title or inferred_title,
        document_type=document_type or inferred_type,
        file_name=file_path.name,
        file_path=str(file_path.resolve()),
        file_hash_sha256=compute_sha256(file_path),
        file_size_bytes=stat.st_size,
        total_pages=total_pages,
        tax_year=tax_year or inferred_ty,
        version=version,
        is_statutory_law=inferred_stat if is_statutory_law is None else is_statutory_law,
    )


def _ocr_page(page: pymupdf.Page, dpi: int = DEFAULT_OCR_DPI, lang: str = DEFAULT_OCR_LANG) -> str:
    """Render a PDF page to an image and run Tesseract OCR."""
    if not _OCR_AVAILABLE or pytesseract is None or Image is None:
        raise RuntimeError("pytesseract / Pillow not installed for OCR.")
    pix = page.get_pixmap(dpi=dpi)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    return pytesseract.image_to_string(img, lang=lang)


def extract_pages_from_pdf(
    file_path: Path,
    source_id: str,
    *,
    enable_ocr: bool = False,
    ocr_dpi: int = DEFAULT_OCR_DPI,
    ocr_lang: str = DEFAULT_OCR_LANG,
    max_pages: Optional[int] = None,
) -> list[ExtractedPage]:
    """Extract page-by-page text from a PDF with optional OCR fallback for scanned pages."""
    pages: list[ExtractedPage] = []
    with pymupdf.open(file_path) as doc:
        limit = min(len(doc), max_pages) if max_pages is not None else len(doc)
        for idx in range(limit):
            page = doc[idx]
            page_num = idx + 1
            text = (page.get_text("text") or "").strip()
            image_count = len(page.get_images(full=False))
            is_scanned_candidate = (
                len(text) < MIN_TEXT_CHARS_FOR_NON_SCANNED and image_count > 0
            )

            ocr_used = False
            ocr_error: Optional[str] = None
            warnings: list[str] = []

            if is_scanned_candidate:
                if enable_ocr:
                    try:
                        ocr_text = _ocr_page(page, dpi=ocr_dpi, lang=ocr_lang).strip()
                        if len(ocr_text) > len(text):
                            text = ocr_text
                            ocr_used = True
                    except Exception as exc:  # noqa: BLE001
                        ocr_error = str(exc)
                        warnings.append(f"OCR failed on page {page_num}: {exc}")
                else:
                    warnings.append(
                        f"Page {page_num} looks scanned ({image_count} image(s), {len(text)} chars); OCR disabled."
                    )

            pages.append(
                ExtractedPage(
                    source_id=source_id,
                    page_number=page_num,
                    text=text,
                    char_count=len(text),
                    image_count=image_count,
                    is_scanned_candidate=is_scanned_candidate,
                    ocr_used=ocr_used,
                    ocr_error=ocr_error,
                    warnings=warnings,
                )
            )
    return pages
