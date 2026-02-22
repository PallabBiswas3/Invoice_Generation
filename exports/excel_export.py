"""
exports/excel_export.py
-----------------------
Exports extracted invoice data to Excel (.xlsx) and CSV formats.
Creates beautiful, formatted Excel files ready for accounting.
"""

import csv
import io
from datetime import datetime
from core.extractor import InvoiceData


def to_excel(invoice: InvoiceData, filename: str = None) -> bytes:
    """Export InvoiceData to a formatted Excel file. Returns bytes."""
    try:
        import openpyxl
        from openpyxl.styles import (
            Font, Fill, PatternFill, Alignment, Border, Side, GradientFill
        )
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise ImportError("Run: pip install openpyxl")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Invoice"

    # ── Styles ──────────────────────────────────────────────────────────
    header_fill   = PatternFill("solid", fgColor="1a1d2e")
    accent_fill   = PatternFill("solid", fgColor="7c6af7")
    alt_fill      = PatternFill("solid", fgColor="f0f0ff")
    total_fill    = PatternFill("solid", fgColor="e8e4ff")

    header_font   = Font(bold=True, color="FFFFFF", size=11)
    title_font    = Font(bold=True, size=16, color="1a1d2e")
    label_font    = Font(bold=True, color="555577", size=9)
    value_font    = Font(size=10, color="1a1d2e")
    total_font    = Font(bold=True, size=11, color="7c6af7")

    thin_border   = Border(
        bottom=Side(style="thin", color="ddddee"),
    )
    box_border    = Border(
        top=Side(style="medium", color="7c6af7"),
        bottom=Side(style="medium", color="7c6af7"),
        left=Side(style="medium", color="7c6af7"),
        right=Side(style="medium", color="7c6af7"),
    )

    center = Alignment(horizontal="center", vertical="center")
    left   = Alignment(horizontal="left",   vertical="center", wrap_text=True)
    right  = Alignment(horizontal="right",  vertical="center")

    # ── Column widths ────────────────────────────────────────────────────
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 30
    ws.column_dimensions["E"].width = 15

    # ── Title ────────────────────────────────────────────────────────────
    ws.merge_cells("A1:E1")
    title_cell = ws["A1"]
    title_cell.value = "INVOICE EXTRACT"
    title_cell.font  = Font(bold=True, size=20, color="7c6af7")
    title_cell.alignment = center
    title_cell.fill = header_fill
    ws.row_dimensions[1].height = 45

    ws.merge_cells("A2:E2")
    sub = ws["A2"]
    sub.value = f"Extracted on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}  |  Confidence: {invoice.confidence:.0%}"
    sub.font  = Font(size=9, color="888899", italic=True)
    sub.alignment = center
    sub.fill = header_fill
    ws.row_dimensions[2].height = 20

    row = 4

    # ── Helper to write a label/value pair ───────────────────────────────
    def write_pair(r, col_a, col_b, label, value):
        ws.cell(r, col_a).value = label
        ws.cell(r, col_a).font  = label_font
        ws.cell(r, col_a).alignment = left

        ws.cell(r, col_b).value = value or "—"
        ws.cell(r, col_b).font  = value_font
        ws.cell(r, col_b).alignment = left
        ws.row_dimensions[r].height = 18

    def section_header(r, title, col_start=1, col_end=5):
        ws.merge_cells(start_row=r, start_column=col_start,
                        end_row=r, end_column=col_end)
        cell = ws.cell(r, col_start)
        cell.value = f"  {title}"
        cell.font  = Font(bold=True, color="FFFFFF", size=10)
        cell.fill  = accent_fill
        cell.alignment = left
        ws.row_dimensions[r].height = 24
        return r + 1

    # ── Vendor Info ───────────────────────────────────────────────────────
    row = section_header(row, "VENDOR INFORMATION")
    write_pair(row, 1, 2, "Vendor Name",    invoice.vendor_name);    row += 1
    write_pair(row, 1, 2, "Address",        invoice.vendor_address); row += 1
    write_pair(row, 1, 2, "Phone",          invoice.vendor_phone);   row += 1
    write_pair(row, 1, 2, "Email",          invoice.vendor_email);   row += 1
    row += 1

    # ── Invoice Details ───────────────────────────────────────────────────
    row = section_header(row, "INVOICE DETAILS")
    write_pair(row, 1, 2, "Invoice Number", invoice.invoice_number)
    write_pair(row, 3, 4, "Invoice Date",   invoice.invoice_date); row += 1
    write_pair(row, 1, 2, "Due Date",       invoice.due_date)
    write_pair(row, 3, 4, "Currency",       invoice.currency);     row += 1
    row += 1

    # ── Customer Info ─────────────────────────────────────────────────────
    row = section_header(row, "CUSTOMER INFORMATION")
    write_pair(row, 1, 2, "Customer Name",  invoice.customer_name);    row += 1
    write_pair(row, 1, 2, "Address",        invoice.customer_address); row += 1
    row += 1

    # ── Line Items ────────────────────────────────────────────────────────
    row = section_header(row, "LINE ITEMS")

    headers = ["Description", "Quantity", "Unit Price", "Total", ""]
    for col, h in enumerate(headers, 1):
        c = ws.cell(row, col)
        c.value     = h
        c.font      = Font(bold=True, color="1a1d2e", size=9)
        c.fill      = PatternFill("solid", fgColor="e0ddff")
        c.alignment = center
        c.border    = thin_border
    row += 1

    for i, item in enumerate(invoice.line_items):
        fill = alt_fill if i % 2 == 0 else PatternFill("solid", fgColor="FFFFFF")
        ws.cell(row, 1).value = item.description; ws.cell(row, 1).fill = fill; ws.cell(row, 1).alignment = left
        ws.cell(row, 2).value = item.quantity;    ws.cell(row, 2).fill = fill; ws.cell(row, 2).alignment = center
        ws.cell(row, 3).value = item.unit_price;  ws.cell(row, 3).fill = fill; ws.cell(row, 3).alignment = right
        ws.cell(row, 4).value = item.total;       ws.cell(row, 4).fill = fill; ws.cell(row, 4).alignment = right
        for col in range(1, 5):
            ws.cell(row, col).font   = value_font
            ws.cell(row, col).border = thin_border
        ws.row_dimensions[row].height = 20
        row += 1

    if not invoice.line_items:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
        ws.cell(row, 1).value     = "No line items found"
        ws.cell(row, 1).font      = Font(italic=True, color="999999")
        ws.cell(row, 1).alignment = center
        row += 1

    row += 1

    # ── Totals ────────────────────────────────────────────────────────────
    row = section_header(row, "TOTALS", col_start=3, col_end=5)

    def total_row(r, label, value, bold=False):
        ws.cell(r, 3).value = label
        ws.cell(r, 3).font  = Font(bold=bold, color="555577", size=10)
        ws.cell(r, 3).alignment = left

        ws.cell(r, 4).value = value or "—"
        ws.cell(r, 4).font  = Font(bold=bold, color="1a1d2e" if not bold else "7c6af7", size=10 if not bold else 12)
        ws.cell(r, 4).alignment = right
        ws.cell(r, 4).border   = thin_border
        ws.row_dimensions[r].height = 20

    total_row(row, "Subtotal",   invoice.subtotal); row += 1
    total_row(row, "Tax",        invoice.tax);      row += 1
    total_row(row, "Discount",   invoice.discount); row += 1
    total_row(row, "TOTAL",      invoice.total, bold=True)
    ws.cell(row, 3).fill = total_fill
    ws.cell(row, 4).fill = total_fill
    row += 2

    # ── Payment & Notes ───────────────────────────────────────────────────
    row = section_header(row, "PAYMENT & NOTES")
    write_pair(row, 1, 2, "Payment Method", invoice.payment_method); row += 1
    write_pair(row, 1, 4, "Notes",          invoice.notes);          row += 1

    # ── Save to bytes ──────────────────────────────────────────────────────
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


def to_csv(invoice: InvoiceData) -> str:
    """Export InvoiceData to CSV string."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["INVOICE DATA EXPORT"])
    writer.writerow([])

    writer.writerow(["VENDOR"])
    writer.writerow(["Name",    invoice.vendor_name])
    writer.writerow(["Address", invoice.vendor_address])
    writer.writerow(["Phone",   invoice.vendor_phone])
    writer.writerow(["Email",   invoice.vendor_email])
    writer.writerow([])

    writer.writerow(["INVOICE DETAILS"])
    writer.writerow(["Invoice Number", invoice.invoice_number])
    writer.writerow(["Invoice Date",   invoice.invoice_date])
    writer.writerow(["Due Date",       invoice.due_date])
    writer.writerow(["Currency",       invoice.currency])
    writer.writerow([])

    writer.writerow(["CUSTOMER"])
    writer.writerow(["Name",    invoice.customer_name])
    writer.writerow(["Address", invoice.customer_address])
    writer.writerow([])

    writer.writerow(["LINE ITEMS"])
    writer.writerow(["Description", "Quantity", "Unit Price", "Total"])
    for item in invoice.line_items:
        writer.writerow([item.description, item.quantity, item.unit_price, item.total])
    writer.writerow([])

    writer.writerow(["TOTALS"])
    writer.writerow(["Subtotal", invoice.subtotal])
    writer.writerow(["Tax",      invoice.tax])
    writer.writerow(["Discount", invoice.discount])
    writer.writerow(["Total",    invoice.total])
    writer.writerow([])

    writer.writerow(["Payment Method", invoice.payment_method])
    writer.writerow(["Notes",          invoice.notes])

    return output.getvalue()