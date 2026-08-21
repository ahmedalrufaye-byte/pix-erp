"""
توليد PDF لأمر شراء فردي - نفس النمط البصري لفاتورة المبيعات (invoice_pdf_service.py)
لكن بألوان مختلفة (أزرق/رمادي) للتمييز البصري السريع بين مستند بيع ومستند شراء.
"""
import io
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import Table, TableStyle
from reportlab.pdfgen import canvas as pdfcanvas

from app.services.pdf_report_service import ar, FONT_NAME

BLUE = colors.HexColor("#2563EB")
DARK = colors.HexColor("#1A1A1A")
GRAY_TEXT = colors.HexColor("#4B5563")
PAGE_W, PAGE_H = A4


def _draw_corner_accents(c: pdfcanvas.Canvas):
    c.setFillColor(DARK)
    c.rect(PAGE_W - 3.2 * cm, PAGE_H - 1.4 * cm, 3.2 * cm, 1.4 * cm, fill=1, stroke=0)
    c.setFillColor(BLUE)
    c.rect(PAGE_W - 3.2 * cm, PAGE_H - 1.9 * cm, 3.2 * cm, 0.5 * cm, fill=1, stroke=0)
    c.setFillColor(DARK)
    c.rect(0, 0, 3.2 * cm, 1.0 * cm, fill=1, stroke=0)
    c.setFillColor(BLUE)
    c.rect(0, 1.0 * cm, 3.2 * cm, 0.4 * cm, fill=1, stroke=0)


def build_purchase_order_pdf(
    *,
    company_name: str,
    branch_name: str,
    order_number: str,
    order_date: str,
    status_label: str,
    supplier_name: str,
    supplier_phone: str,
    supplier_address: str,
    note: str,
    items: list[dict],  # {"name": str, "quantity": Decimal, "unit_cost": Decimal, "total": Decimal, "description": str|None}
    subtotal: Decimal,
    discount: Decimal,
    shipping: Decimal,
    total: Decimal,
) -> bytes:
    buffer = io.BytesIO()
    c = pdfcanvas.Canvas(buffer, pagesize=A4)
    _draw_corner_accents(c)

    right_margin = PAGE_W - 2 * cm

    c.setFont(FONT_NAME, 20)
    c.setFillColor(DARK)
    c.drawRightString(right_margin, PAGE_H - 2.6 * cm, ar("أمر شراء"))

    c.setFont(FONT_NAME, 11)
    c.setFillColor(GRAY_TEXT)
    c.drawRightString(right_margin, PAGE_H - 3.3 * cm, ar(f"{company_name} - {branch_name}"))

    c.setFont(FONT_NAME, 10)
    c.drawString(2 * cm, PAGE_H - 2.6 * cm, ar(f"رقم الأمر: {order_number}"))
    c.drawString(2 * cm, PAGE_H - 3.1 * cm, ar(f"التاريخ: {order_date}"))
    c.drawString(2 * cm, PAGE_H - 3.6 * cm, ar(f"الحالة: {status_label}"))

    y = PAGE_H - 5 * cm
    c.setFont(FONT_NAME, 11)
    c.setFillColor(DARK)
    c.drawRightString(right_margin, y, ar("بيانات المورّد"))
    c.setFont(FONT_NAME, 10)
    c.setFillColor(GRAY_TEXT)
    c.drawRightString(right_margin, y - 0.6 * cm, ar(f"اسم المورّد: {supplier_name or '—'}"))
    c.drawRightString(right_margin, y - 1.1 * cm, ar(f"العنوان: {supplier_address or '—'}"))
    c.drawRightString(right_margin, y - 1.6 * cm, ar(f"رقم الهاتف: {supplier_phone or '—'}"))

    table_top = y - 2.6 * cm
    header = [ar("الإجمالي"), ar("سعر التكلفة"), ar("الكمية"), ar("اسم الصنف"), ar("#")]
    rows = [header]
    for idx, it in enumerate(items, start=1):
        rows.append([
            f"{it['total']:,.0f}",
            f"{it['unit_cost']:,.0f}",
            f"{it['quantity']:,.0f}",
            ar(it["name"]),
            str(idx),
        ])

    col_widths = [3 * cm, 3 * cm, 2.2 * cm, 7.3 * cm, 1.5 * cm]
    table = Table(rows, colWidths=col_widths)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    table_w, table_h = table.wrapOn(c, 0, 0)
    table.drawOn(c, right_margin - table_w, table_top - table_h)

    totals_y = table_top - table_h - 1 * cm
    c.setFont(FONT_NAME, 10)
    c.setFillColor(GRAY_TEXT)
    c.drawRightString(right_margin, totals_y, ar(f"الإجمالي الفرعي: {subtotal:,.0f} د.ع"))
    c.drawRightString(right_margin, totals_y - 0.55 * cm, ar(f"الخصم: {discount:,.0f} د.ع"))
    c.drawRightString(right_margin, totals_y - 1.1 * cm, ar(f"الشحن: {shipping:,.0f} د.ع"))

    band_y = totals_y - 2 * cm
    c.setFillColor(BLUE)
    c.rect(right_margin - 8 * cm, band_y - 0.35 * cm, 8 * cm, 1 * cm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont(FONT_NAME, 13)
    c.drawRightString(right_margin - 0.3 * cm, band_y, ar(f"الإجمالي الكلي: {total:,.0f} د.ع"))

    if note:
        c.setFont(FONT_NAME, 9)
        c.setFillColor(GRAY_TEXT)
        c.drawRightString(right_margin, band_y - 1.1 * cm, ar(f"ملاحظات: {note}"))

    sig_y = 4.5 * cm
    c.setFillColor(GRAY_TEXT)
    c.setFont(FONT_NAME, 10)
    c.drawString(2 * cm, sig_y, ar("توقيع المسؤول: ______________________"))
    c.drawString(2 * cm, sig_y - 0.7 * cm, ar("توقيع المورّد: ______________________"))

    c.showPage()
    c.save()
    return buffer.getvalue()
