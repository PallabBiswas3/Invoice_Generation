"""
api/server.py
-------------
FastAPI backend for the Invoice Extractor.
Handles file uploads, extraction, and export downloads.

Run: uvicorn api.server:app --reload --port 8000
"""

import io
import json
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, JSONResponse
from fastapi.staticfiles import StaticFiles

from core.extractor import InvoiceExtractor, InvoiceData, check_ollama, list_models
from exports.excel_export import to_excel, to_csv

app = FastAPI(title="AI Invoice Extractor", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory store for extracted invoices (keyed by extract_id)
_extractions: dict[str, dict] = {}

extractor = InvoiceExtractor()


def invoice_to_dict(invoice: InvoiceData) -> dict:
    return {
        "vendor_name":      invoice.vendor_name,
        "vendor_address":   invoice.vendor_address,
        "vendor_phone":     invoice.vendor_phone,
        "vendor_email":     invoice.vendor_email,
        "invoice_number":   invoice.invoice_number,
        "invoice_date":     invoice.invoice_date,
        "due_date":         invoice.due_date,
        "customer_name":    invoice.customer_name,
        "customer_address": invoice.customer_address,
        "line_items": [
            {
                "description": item.description,
                "quantity":    item.quantity,
                "unit_price":  item.unit_price,
                "total":       item.total,
            }
            for item in invoice.line_items
        ],
        "subtotal":       invoice.subtotal,
        "tax":            invoice.tax,
        "discount":       invoice.discount,
        "total":          invoice.total,
        "currency":       invoice.currency,
        "payment_method": invoice.payment_method,
        "notes":          invoice.notes,
        "confidence":     invoice.confidence,
        "error":          invoice.error,
    }


@app.get("/health")
async def health():
    ollama_ok = check_ollama()
    models    = list_models() if ollama_ok else []
    llava_ok  = any("llava" in m for m in models)
    return {
        "status":      "ok",
        "ollama":      ollama_ok,
        "llava_ready": llava_ok,
        "models":      models,
    }


@app.post("/extract")
async def extract_invoice(file: UploadFile = File(...)):
    """Upload an invoice image or PDF and extract structured data."""

    allowed = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".pdf"}
    suffix  = Path(file.filename).suffix.lower()

    if suffix not in allowed:
        raise HTTPException(400, f"Unsupported file type: {suffix}. Allowed: {allowed}")

    file_bytes = await file.read()

    if len(file_bytes) > 20 * 1024 * 1024:  # 20MB limit
        raise HTTPException(400, "File too large. Max 20MB.")

    # Extract
    invoice = extractor.extract_from_bytes(file_bytes, file.filename)

    # Store result
    extract_id = str(uuid.uuid4())[:8]
    _extractions[extract_id] = {
        "invoice":   invoice,
        "filename":  file.filename,
        "extracted": datetime.now().isoformat(),
    }

    return {
        "extract_id": extract_id,
        "filename":   file.filename,
        "data":       invoice_to_dict(invoice),
    }


@app.get("/download/excel/{extract_id}")
async def download_excel(extract_id: str):
    """Download extracted data as formatted Excel file."""
    if extract_id not in _extractions:
        raise HTTPException(404, "Extract ID not found")

    invoice  = _extractions[extract_id]["invoice"]
    filename = _extractions[extract_id]["filename"]
    xlsx     = to_excel(invoice)

    stem = Path(filename).stem
    return Response(
        content=xlsx,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{stem}_extracted.xlsx"'}
    )


@app.get("/download/csv/{extract_id}")
async def download_csv(extract_id: str):
    """Download extracted data as CSV."""
    if extract_id not in _extractions:
        raise HTTPException(404, "Extract ID not found")

    invoice  = _extractions[extract_id]["invoice"]
    filename = _extractions[extract_id]["filename"]
    csv_data = to_csv(invoice)

    stem = Path(filename).stem
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{stem}_extracted.csv"'}
    )


@app.get("/download/json/{extract_id}")
async def download_json(extract_id: str):
    """Download extracted data as JSON."""
    if extract_id not in _extractions:
        raise HTTPException(404, "Extract ID not found")

    invoice = _extractions[extract_id]["invoice"]
    return JSONResponse(content=invoice_to_dict(invoice))


# Serve frontend
ui_path = Path(__file__).parent.parent / "ui"
if ui_path.exists():
    app.mount("/", StaticFiles(directory=str(ui_path), html=True), name="ui")