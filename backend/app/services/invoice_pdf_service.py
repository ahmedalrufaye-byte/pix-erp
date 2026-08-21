"""
توليد PDF لفاتورة بيع فردية - تصميم مستوحى من مرجع بصري قدّمه المستخدم
(أسود/أصفر، شعار مبسّط، جدول أصناف، إجمالي مميّز، توقيع، Amount Due).

يعيد استخدام نفس أدوات تهيئة العربي (ar()) والخط (Tajawal مع fallback) المستخدمة
أصلاً بتقارير الميزانية - راجع pdf_report_service.py لنفس الملاحظة حول ملف الخط.
"""
import io
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import Table, TableStyle
from reportlab.pdfgen import canvas as pdfcanvas

from app.services.pdf_report_service import ar, FONT_NAME

# لوحة ألوان مطابقة للمرجع البصري
YELLOW = colors.HexColor("#F5C518")
BLACK = colors.HexColor("#1A1A1A")
GRAY_TEXT = colors.HexColor("#4B5563")
PAGE_W, PAGE_H = A4


def _draw_corner_accents(c: pdfcanvas.Canvas):
    """زوايا سوداء/صفراء بسيطة أعلى اليمين وأسفل اليسار - نفس روح المرجع البصري."""
    c.setFillColor(BLACK)
    c.rect(PAGE_W - 3.2 * cm, PAGE_H - 1.4 * cm, 3.2 * cm, 1.4 * cm, fill=1, stroke=0)
    c.setFillColor(YELLOW)
    c.rect(PAGE_W - 3.2 * cm, PAGE_H - 1.9 * cm, 3.2 * cm, 0.5 * cm, fill=1, stroke=0)

    c.setFillColor(BLACK)
    c.rect(0, 0, 3.2 * cm, 1.0 * cm, fill=1, stroke=0)
    c.setFillColor(YELLOW)
    c.rect(0, 1.0 * cm, 3.2 * cm, 0.4 * cm, fill=1, stroke=0)


def build_sales_invoice_pdf(
    *,
    company_name: str,
    branch_name: str,
    invoice_number: str,
    issue_date: str,
    customer_name: str,
    customer_address: str,
    customer_phone: str,
    payment_method_label: str,
    items: list[dict],  # كل عنصر: {"name": str, "quantity": Decimal, "unit_price": Decimal, "total": Decimal}
    subtotal: Decimal,
    discount: Decimal,
    tax_total: Decimal,
    total: Decimal,
    paid_amount: Decimal,
) -> bytes:
    buffer = io.BytesIO()
    c = pdfcanvas.Canvas(buffer, pagesize=A4)

    _draw_corner_accents(c)

    right_margin = PAGE_W - 2 * cm

    # ---------- الترويسة: اسم الشركة + عنوان الفاتورة ----------
    c.setFont(FONT_NAME, 20)
    c.setFillColor(BLACK)
    c.drawRightString(right_margin, PAGE_H - 2.6 * cm, ar("فاتورة مبيعات"))

    c.setFont(FONT_NAME, 11)
    c.setFillColor(GRAY_TEXT)
    c.drawRightString(right_margin, PAGE_H - 3.3 * cm, ar(f"{company_name} - {branch_name}"))

    c.setFont(FONT_NAME, 10)
    c.drawString(2 * cm, PAGE_H - 2.6 * cm, ar(f"رقم الفاتورة: {invoice_number}"))
    c.drawString(2 * cm, PAGE_H - 3.1 * cm, ar(f"التاريخ: {issue_date}"))
    c.drawString(2 * cm, PAGE_H - 3.6 * cm, ar(f"طريقة الدفع: {payment_method_label}"))

    # ---------- معلومات العميل ----------
    y = PAGE_H - 5 * cm
    c.setFont(FONT_NAME, 11)
    c.setFillColor(BLACK)
    c.drawRightString(right_margin, y, ar("بيانات العميل"))
    c.setFont(FONT_NAME, 10)
    c.setFillColor(GRAY_TEXT)
    c.drawRightString(right_margin, y - 0.6 * cm, ar(f"اسم العميل: {customer_name or '—'}"))
    c.drawRightString(right_margin, y - 1.1 * cm, ar(f"العنوان: {customer_address or '—'}"))
    c.drawRightString(right_margin, y - 1.6 * cm, ar(f"رقم الهاتف: {customer_phone or '—'}"))

    # ---------- جدول الأصناف (مرتّب ليمين=البداية، بنفس منطق القراءة العربية) ----------
    table_top = y - 2.6 * cm
    header = [ar("الإجمالي"), ar("سعر الوحدة"), ar("الكمية"), ar("اسم الصنف"), ar("#")]
    rows = [header]
    for idx, it in enumerate(items, start=1):
        rows.append([
            f"{it['total']:,.0f}",
            f"{it['unit_price']:,.0f}",
            f"{it['quantity']:,.0f}",
            ar(it["name"]),
            str(idx),
        ])

    col_widths = [3 * cm, 3 * cm, 2.2 * cm, 7.3 * cm, 1.5 * cm]
    table = Table(rows, colWidths=col_widths)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLACK),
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

    # ---------- الإجماليات ----------
    totals_y = table_top - table_h - 1 * cm
    c.setFont(FONT_NAME, 10)
    c.setFillColor(GRAY_TEXT)
    c.drawRightString(right_margin, totals_y, ar(f"الإجمالي الفرعي: {subtotal:,.0f} د.ع"))
    c.drawRightString(right_margin, totals_y - 0.55 * cm, ar(f"الخصم: {discount:,.0f} د.ع"))
    c.drawRightString(right_margin, totals_y - 1.1 * cm, ar(f"الضريبة: {tax_total:,.0f} د.ع"))

    # شريط الإجمالي الكلي المميّز (أصفر)
    band_y = totals_y - 1.9 * cm
    c.setFillColor(YELLOW)
    c.rect(right_margin - 8 * cm, band_y - 0.35 * cm, 8 * cm, 1 * cm, fill=1, stroke=0)
    c.setFillColor(BLACK)
    c.setFont(FONT_NAME, 13)
    c.drawRightString(right_margin - 0.3 * cm, band_y, ar(f"الإجمالي الكلي: {total:,.0f} د.ع"))

    # ---------- توقيع البائع ----------
    sig_y = 4.5 * cm
    c.setFillColor(GRAY_TEXT)
    c.setFont(FONT_NAME, 10)
    c.drawString(2 * cm, sig_y, ar("توقيع البائع: ______________________"))

    # ---------- المبلغ المستحق (أسفل اليسار) ----------
    due = total - paid_amount
    c.setFont(FONT_NAME, 12)
    c.setFillColor(BLACK)
    c.drawString(2 * cm, 2.3 * cm, ar(f"المبلغ المستحق: {due:,.0f} د.ع"))
    c.setFont(FONT_NAME, 9)
    c.setFillColor(GRAY_TEXT)
    c.drawString(2 * cm, 1.7 * cm, ar(f"المدفوع: {paid_amount:,.0f} د.ع من إجمالي {total:,.0f} د.ع"))

    c.showPage()
    c.save()
    return buffer.getvalue()
