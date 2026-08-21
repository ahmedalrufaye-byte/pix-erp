"""توليد PDF لسند صرف مصروف - نفس النمط البصري لبقية المستندات (invoice_pdf_service،
purchase_pdf_service) بلون أحمر/داكن للتمييز البصري السريع (مصروف = خروج نقدية)."""
import io
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas as pdfcanvas

from app.services.pdf_report_service import ar, FONT_NAME

RED = colors.HexColor("#DC2626")
DARK = colors.HexColor("#1A1A1A")
GRAY_TEXT = colors.HexColor("#4B5563")
PAGE_W, PAGE_H = A4

DOCUMENT_TYPE_LABELS = {
    "PAYMENT_VOUCHER": "سند صرف",
    "RECEIPT": "وصل",
    "ACCOUNT_STATEMENT": "قائمة حساب",
    "SPECIAL_APPROVAL": "موافقة خاصة",
    "OFFICIAL_LETTER": "كتاب رسمي من المقر",
}


def _draw_corner_accents(c: pdfcanvas.Canvas):
    c.setFillColor(DARK)
    c.rect(PAGE_W - 3.2 * cm, PAGE_H - 1.4 * cm, 3.2 * cm, 1.4 * cm, fill=1, stroke=0)
    c.setFillColor(RED)
    c.rect(PAGE_W - 3.2 * cm, PAGE_H - 1.9 * cm, 3.2 * cm, 0.5 * cm, fill=1, stroke=0)
    c.setFillColor(DARK)
    c.rect(0, 0, 3.2 * cm, 1.0 * cm, fill=1, stroke=0)
    c.setFillColor(RED)
    c.rect(0, 1.0 * cm, 3.2 * cm, 0.4 * cm, fill=1, stroke=0)


def build_expense_pdf(
    *,
    company_name: str,
    branch_name: str,
    expense_number: str,
    expense_date: str,
    status_label: str,
    category_name: str,
    description: str,
    supplier_name: str,
    cost_center_name: str,
    payment_method_label: str,
    document_type: str,
    receipt_number: str,
    amount: Decimal,
    created_by_name: str,
    approved_by_name: str,
) -> bytes:
    buffer = io.BytesIO()
    c = pdfcanvas.Canvas(buffer, pagesize=A4)
    _draw_corner_accents(c)

    right_margin = PAGE_W - 2 * cm
    doc_type_label = DOCUMENT_TYPE_LABELS.get(document_type, document_type)

    c.setFont(FONT_NAME, 20)
    c.setFillColor(DARK)
    c.drawRightString(right_margin, PAGE_H - 2.6 * cm, ar("سند صرف مصروف"))

    c.setFont(FONT_NAME, 11)
    c.setFillColor(GRAY_TEXT)
    c.drawRightString(right_margin, PAGE_H - 3.3 * cm, ar(f"{company_name} - {branch_name}"))

    c.setFont(FONT_NAME, 10)
    c.drawString(2 * cm, PAGE_H - 2.6 * cm, ar(f"رقم السند: {expense_number}"))
    c.drawString(2 * cm, PAGE_H - 3.1 * cm, ar(f"التاريخ: {expense_date}"))
    c.drawString(2 * cm, PAGE_H - 3.6 * cm, ar(f"الحالة: {status_label}"))

    y = PAGE_H - 5.2 * cm
    c.setFont(FONT_NAME, 11)
    c.setFillColor(DARK)
    c.drawRightString(right_margin, y, ar("تفاصيل المصروف"))
    c.setFont(FONT_NAME, 10)
    c.setFillColor(GRAY_TEXT)
    lines = [
        f"الفئة: {category_name or '—'}",
        f"الوصف: {description or '—'}",
        f"المورّد: {supplier_name or '—'}",
        f"مركز التكلفة: {cost_center_name or '—'}",
        f"طريقة الدفع: {payment_method_label}",
        f"نوع المستند الداعم: {doc_type_label}" + (f" (رقم: {receipt_number})" if receipt_number else ""),
    ]
    for i, line in enumerate(lines):
        c.drawRightString(right_margin, y - (i + 1) * 0.55 * cm, ar(line))

    band_y = y - (len(lines) + 2) * 0.55 * cm
    c.setFillColor(RED)
    c.rect(right_margin - 8 * cm, band_y - 0.35 * cm, 8 * cm, 1.1 * cm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont(FONT_NAME, 14)
    c.drawRightString(right_margin - 0.3 * cm, band_y, ar(f"المبلغ المصروف: {amount:,.0f} د.ع"))

    sig_y = 4.5 * cm
    c.setFillColor(GRAY_TEXT)
    c.setFont(FONT_NAME, 10)
    c.drawString(2 * cm, sig_y, ar(f"سجّله: {created_by_name or '______________________'}"))
    c.drawString(2 * cm, sig_y - 0.7 * cm, ar(f"اعتمده: {approved_by_name or '______________________'}"))
    c.drawRightString(right_margin, sig_y, ar("توقيع المستلم: ______________________"))

    c.showPage()
    c.save()
    return buffer.getvalue()
