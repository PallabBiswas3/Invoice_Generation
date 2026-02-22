"""
cli.py
------
Command-line interface for the Invoice Extractor.
Useful for batch processing or quick testing.

Usage:
    python cli.py invoice.jpg
    python cli.py receipt.png --format excel
    python cli.py invoice.pdf --format csv
"""

import sys
import os
import argparse
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))

from core.extractor import InvoiceExtractor, check_ollama, list_models
from exports.excel_export import to_excel, to_csv


def print_invoice(invoice):
    print("\n" + "═" * 55)
    print("  EXTRACTED INVOICE DATA")
    print("═" * 55)

    def row(label, value):
        if value:
            print(f"  {label:<20} {value}")

    print("\n── VENDOR ─────────────────────────────────────────────")
    row("Name:",        invoice.vendor_name)
    row("Address:",     invoice.vendor_address)
    row("Phone:",       invoice.vendor_phone)
    row("Email:",       invoice.vendor_email)

    print("\n── INVOICE ─────────────────────────────────────────────")
    row("Invoice #:",   invoice.invoice_number)
    row("Date:",        invoice.invoice_date)
    row("Due Date:",    invoice.due_date)
    row("Currency:",    invoice.currency)

    print("\n── CUSTOMER ────────────────────────────────────────────")
    row("Name:",        invoice.customer_name)
    row("Address:",     invoice.customer_address)

    if invoice.line_items:
        print("\n── LINE ITEMS ──────────────────────────────────────────")
        print(f"  {'Description':<28} {'Qty':>6} {'Unit Price':>12} {'Total':>12}")
        print("  " + "─" * 60)
        for item in invoice.line_items:
            desc = (item.description[:27] + "…") if len(item.description) > 28 else item.description
            print(f"  {desc:<28} {item.quantity:>6} {item.unit_price:>12} {item.total:>12}")

    print("\n── TOTALS ──────────────────────────────────────────────")
    row("Subtotal:",    invoice.subtotal)
    row("Tax:",         invoice.tax)
    row("Discount:",    invoice.discount)
    row("TOTAL:",       invoice.total)

    print("\n── PAYMENT ─────────────────────────────────────────────")
    row("Method:",      invoice.payment_method)
    row("Notes:",       invoice.notes)

    print(f"\n  Confidence: {invoice.confidence:.0%}")

    if invoice.error:
        print(f"\n  ⚠ Warning: {invoice.error}")

    print("═" * 55 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="AI Invoice Extractor — extract structured data from invoices"
    )
    parser.add_argument("file",   help="Invoice file (JPG, PNG, PDF)")
    parser.add_argument("--format", choices=["print", "excel", "csv", "json"],
                        default="print", help="Output format (default: print)")
    parser.add_argument("--output", help="Output file path (optional)")
    args = parser.parse_args()

    # Check Ollama
    if not check_ollama():
        print("❌ Ollama is not running!")
        print("   Install: https://ollama.com/download/windows")
        print("   Then run: ollama serve")
        sys.exit(1)

    models = list_models()
    if not any("llava" in m for m in models):
        print("❌ LLaVA model not found!")
        print("   Run: ollama pull llava")
        sys.exit(1)

    if not Path(args.file).exists():
        print(f"❌ File not found: {args.file}")
        sys.exit(1)

    print(f"✓ Ollama ready | Extracting: {args.file}")
    print("  (This may take 15–60 seconds...)\n")

    extractor = InvoiceExtractor()
    invoice   = extractor.extract_from_file(args.file)

    stem = Path(args.file).stem

    if args.format == "print":
        print_invoice(invoice)

    elif args.format == "excel":
        out_path = args.output or f"{stem}_extracted.xlsx"
        xlsx = to_excel(invoice)
        with open(out_path, "wb") as f:
            f.write(xlsx)
        print(f"✓ Excel saved: {out_path}")

    elif args.format == "csv":
        out_path = args.output or f"{stem}_extracted.csv"
        csv_data = to_csv(invoice)
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            f.write(csv_data)
        print(f"✓ CSV saved: {out_path}")

    elif args.format == "json":
        import json
        from dataclasses import asdict
        out_path = args.output or f"{stem}_extracted.json"

        data = {
            "vendor_name": invoice.vendor_name,
            "vendor_address": invoice.vendor_address,
            "vendor_phone": invoice.vendor_phone,
            "vendor_email": invoice.vendor_email,
            "invoice_number": invoice.invoice_number,
            "invoice_date": invoice.invoice_date,
            "due_date": invoice.due_date,
            "customer_name": invoice.customer_name,
            "customer_address": invoice.customer_address,
            "line_items": [
                {"description": i.description, "quantity": i.quantity,
                 "unit_price": i.unit_price, "total": i.total}
                for i in invoice.line_items
            ],
            "subtotal": invoice.subtotal,
            "tax": invoice.tax,
            "discount": invoice.discount,
            "total": invoice.total,
            "currency": invoice.currency,
            "payment_method": invoice.payment_method,
            "notes": invoice.notes,
            "confidence": invoice.confidence,
        }
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"✓ JSON saved: {out_path}")


if __name__ == "__main__":
    main()