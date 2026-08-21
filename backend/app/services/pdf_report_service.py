import io
from decimal import Decimal

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# خط عربي مدمج مع reportlab (Amiri الافتراضي غير متوفر، لذا نسجل الخط عند وجوده)
# ملاحظة: يجب وضع ملف خط عربي (مثل Tajawal-Regular.ttf) داخل backend/app/assets/fonts/
# وإلا سيستخدم reportlab خطًا افتراضيًا لا يدعم العربية بشكل كامل - راجع README لتحميل الخط.
FONT_NAME = "Tajawal"
FONT_PATH = "app/assets/fonts/Tajawal-Regular.ttf"

try:
    pdfmetrics.registerFont(TTFont(FONT_NAME, FONT_PATH))
except Exception:
    FONT_NAME = "Helvetica"  # fallback مؤقت - النص العربي لن يظهر بشكل صحيح بدون الخط


def ar(text: str) -> str:
    """يهيئ النص العربي للعرض الصحيح (تشكيل الحروف المتصلة + اتجاه RTL) داخل PDF"""
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def _company_header(company_name: str, branch_name: str, report_title: str) -> list:
    style_title = ParagraphStyle("title", fontName=FONT_NAME, fontSize=16, alignment=1, spaceAfter=4)
    style_sub = ParagraphStyle("sub", fontName=FONT_NAME, fontSize=11, alignment=1, textColor=colors.grey)
    return [
        Paragraph(ar(company_name), style_title),
        Paragraph(ar(f"{report_title} - {branch_name}"), style_sub),
        Spacer(1, 0.6 * cm),
    ]


def _table_style(header_bg=colors.HexColor("#1E3A5F")) -> TableStyle:
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
    ])


def build_trial_balance_pdf(data: dict, company_name: str, branch_name: str) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5 * cm)
    elements = _company_header(company_name, branch_name, "ميزان المراجعة")

    table_data = [[ar("دائن"), ar("مدين"), ar("اسم الحساب"), ar("الرمز")]]
    for row in data["rows"]:
        table_data.append([
            f"{row['credit']:,.0f}" if row["credit"] else "-",
            f"{row['debit']:,.0f}" if row["debit"] else "-",
            ar(row["name"]),
            row["code"],
        ])
    table_data.append([f"{data['total_credit']:,.0f}", f"{data['total_debit']:,.0f}", ar("الإجمالي"), ""])

    table = Table(table_data, colWidths=[3.5 * cm, 3.5 * cm, 7 * cm, 2 * cm])
    table.setStyle(_table_style())
    elements.append(table)

    if not data["is_balanced"]:
        elements.append(Spacer(1, 0.4 * cm))
        warn_style = ParagraphStyle("warn", fontName=FONT_NAME, fontSize=10, textColor=colors.red, alignment=1)
        elements.append(Paragraph(ar("تنبيه: الميزان غير متوازن - يرجى مراجعة القيود"), warn_style))

    doc.build(elements)
    return buffer.getvalue()


def build_income_statement_pdf(data: dict, company_name: str, branch_name: str) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5 * cm)
    elements = _company_header(company_name, branch_name, "قائمة الدخل (الأرباح والخسائر)")

    def section(title: str, rows: list, total: Decimal, total_label: str):
        rows_data = [[ar("المبلغ"), ar("الحساب")]]
        for r in rows:
            rows_data.append([f"{r['amount']:,.0f}", ar(r["name"])])
        rows_data.append([f"{total:,.0f}", ar(total_label)])
        t = Table(rows_data, colWidths=[4 * cm, 11 * cm])
        t.setStyle(_table_style())
        return [Paragraph(ar(title), ParagraphStyle("h", fontName=FONT_NAME, fontSize=12, spaceBefore=10, spaceAfter=6)), t]

    elements += section("الإيرادات", data["revenues"], data["total_revenue"], "إجمالي الإيرادات")
    elements += section("تكلفة البضاعة المباعة", data["cogs"], data["total_cogs"], "إجمالي التكلفة")
    elements.append(Paragraph(
        ar(f"مجمل الربح: {data['gross_profit']:,.0f} د.ع"),
        ParagraphStyle("gp", fontName=FONT_NAME, fontSize=12, spaceBefore=6, spaceAfter=10, alignment=1),
    ))
    elements += section("المصروفات التشغيلية", data["expenses"], data["total_expenses"], "إجمالي المصروفات")

    net_color = colors.HexColor("#2F855A") if data["net_profit"] >= 0 else colors.HexColor("#C53030")
    elements.append(Paragraph(
        ar(f"صافي الربح: {data['net_profit']:,.0f} د.ع"),
        ParagraphStyle("np", fontName=FONT_NAME, fontSize=14, spaceBefore=14, alignment=1, textColor=net_color),
    ))

    doc.build(elements)
    return buffer.getvalue()


def build_balance_sheet_pdf(data: dict, company_name: str, branch_name: str) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5 * cm)
    elements = _company_header(company_name, branch_name, "الميزانية العمومية")

    def section(title: str, rows: list, total: Decimal, total_label: str):
        rows_data = [[ar("المبلغ"), ar("الحساب")]]
        for r in rows:
            rows_data.append([f"{r['amount']:,.0f}", ar(r["name"])])
        rows_data.append([f"{total:,.0f}", ar(total_label)])
        t = Table(rows_data, colWidths=[4 * cm, 11 * cm])
        t.setStyle(_table_style())
        return [Paragraph(ar(title), ParagraphStyle("h", fontName=FONT_NAME, fontSize=12, spaceBefore=10, spaceAfter=6)), t]

    elements += section("الأصول", data["assets"], data["total_assets"], "إجمالي الأصول")
    elements += section("الخصوم", data["liabilities"], data["total_liabilities"], "إجمالي الخصوم")
    elements += section("حقوق الملكية", data["equity"], data["total_equity"], "إجمالي حقوق الملكية")

    if not data["is_balanced"]:
        elements.append(Spacer(1, 0.4 * cm))
        warn_style = ParagraphStyle("warn", fontName=FONT_NAME, fontSize=10, textColor=colors.red, alignment=1)
        elements.append(Paragraph(ar("تنبيه: الميزانية غير متوازنة (الأصول \u2260 الخصوم + حقوق الملكية)"), warn_style))
    else:
        ok_style = ParagraphStyle("ok", fontName=FONT_NAME, fontSize=10, textColor=colors.HexColor("#2F855A"), alignment=1)
        elements.append(Paragraph(ar("الأصول = الخصوم + حقوق الملكية \u2713"), ok_style))

    doc.build(elements)
    return buffer.getvalue()


def build_payroll_pdf(data: dict, company_name: str, branch_name: str, month: str) -> bytes:
    """
    مسير الرواتب النهائي الشهري بكافة التفاصيل: صف لكل موظف (الأساسي/البدلات/الإضافي/
    المكافآت/الخصومات/الصافي) + صف إجمالي بالأسفل - نفس نمط التقارير الجدولية الأخرى.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5 * cm)
    elements = _company_header(company_name, branch_name, f"مسير الرواتب النهائي - {month}")

    table_data = [[
        ar("الصافي"), ar("الخصومات"), ar("المكافآت"), ar("الإضافي"), ar("البدلات"), ar("الأساسي"), ar("الموظف"),
    ]]
    total_basic = total_allowances = total_overtime = total_bonuses = total_deductions = total_net = Decimal("0")
    for row in data["lines"]:
        table_data.append([
            f"{row['net_salary']:,.0f}",
            f"{row['total_deductions']:,.0f}" if row["total_deductions"] else "-",
            f"{row['total_bonuses']:,.0f}" if row["total_bonuses"] else "-",
            f"{row['total_overtime']:,.0f}" if row["total_overtime"] else "-",
            f"{row['total_allowances']:,.0f}" if row["total_allowances"] else "-",
            f"{row['basic_salary']:,.0f}",
            ar(row["employee_name"]),
        ])
        total_basic += row["basic_salary"]
        total_allowances += row["total_allowances"]
        total_overtime += row["total_overtime"]
        total_bonuses += row["total_bonuses"]
        total_deductions += row["total_deductions"]
        total_net += row["net_salary"]

    table_data.append([
        f"{total_net:,.0f}", f"{total_deductions:,.0f}", f"{total_bonuses:,.0f}",
        f"{total_overtime:,.0f}", f"{total_allowances:,.0f}", f"{total_basic:,.0f}", ar("الإجمالي"),
    ])

    table = Table(table_data, colWidths=[2.2 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 3.5 * cm])
    style = _table_style()
    style.add("FONTNAME", (0, -1), (-1, -1), FONT_NAME)
    style.add("FONTSIZE", (0, -1), (-1, -1), 11)
    style.add("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#EDF2F7"))
    table.setStyle(style)
    elements.append(table)

    elements.append(Spacer(1, 0.7 * cm))
    summary_style = ParagraphStyle("summary", fontName=FONT_NAME, fontSize=13, alignment=1, spaceAfter=6)
    elements.append(Paragraph(ar(f"عدد الموظفين: {len(data['lines'])}"), summary_style))
    total_style = ParagraphStyle("total", fontName=FONT_NAME, fontSize=16, alignment=1, textColor=colors.HexColor("#1E3A5F"))
    elements.append(Paragraph(ar(f"صافي المبلغ المطلوب للدفع: {total_net:,.0f} د.ع"), total_style))

    doc.build(elements)
    return buffer.getvalue()
