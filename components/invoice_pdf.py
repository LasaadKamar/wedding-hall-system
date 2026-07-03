"""
Export module - PDF invoices and Excel reports
"""
import io
import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer, Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

import arabic_reshaper
from bidi.algorithm import get_display

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from utils import format_currency, format_date_ar, period_label

GOLD = colors.HexColor("#D4AF37")
DARK = colors.HexColor("#2C2C2C")

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\tahoma.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
]

_FONT_NAME = "Helvetica"
for _path in FONT_CANDIDATES:
    if os.path.exists(_path):
        try:
            pdfmetrics.registerFont(TTFont("ArabicFont", _path))
            _FONT_NAME = "ArabicFont"
            break
        except Exception:
            continue


def ar(text):
    """Reshape and reorder Arabic text for correct PDF rendering."""
    if not text:
        return ""
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)


def generate_invoice_pdf(invoice):
    """Generate a PDF invoice from an invoice dict (from financial.calculate_full_invoice)."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20 * mm, bottomMargin=20 * mm,
                             leftMargin=15 * mm, rightMargin=15 * mm)

    r = invoice['reservation']
    elements = []

    title_style = ParagraphStyle(
        "TitleAr", fontName=_FONT_NAME, fontSize=20, leading=28, alignment=1,
        textColor=GOLD, spaceAfter=10
    )
    sub_style = ParagraphStyle(
        "SubAr", fontName=_FONT_NAME, fontSize=11, leading=16, alignment=1,
        textColor=DARK, spaceAfter=12
    )
    section_style = ParagraphStyle(
        "SectionAr", fontName=_FONT_NAME, fontSize=13, alignment=2,
        textColor=DARK, spaceBefore=10, spaceAfter=6
    )

    elements.append(Paragraph(ar("قاعة الأفراح الملكية"), title_style))
    elements.append(Paragraph(ar(f"فاتورة حجز رقم {r['reservation_number']}"), sub_style))
    elements.append(Spacer(1, 8))

    info_data = [
        [ar(format_date_ar(r['date'])), ar("التاريخ")],
        [ar(period_label(r['period'])), ar("الفترة")],
        [ar(r['customer_name']), ar("اسم العميل")],
        [ar(r['phone'] or "-"), ar("الهاتف")],
        [str(r['guests_count']), ar("عدد الضيوف")],
    ]
    info_table = Table(info_data, colWidths=[100 * mm, 60 * mm])
    info_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#EEEEEE")),
        ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#FFF9F0")),
    ]))
    elements.append(info_table)

    elements.append(Paragraph(ar("تفاصيل التكاليف"), section_style))

    cost_rows = [
        [format_currency(invoice['hall_price']), ar("سعر القاعة الأساسي")],
        [format_currency(invoice['dishes_total']), ar("تكلفة الأطباق")],
        [format_currency(invoice['chef_fee']), ar("أجرة الشيف")],
        [format_currency(invoice['workers_total']), ar("تكلفة العمال")],
        [format_currency(invoice['photography_total']), ar("باقة التصوير")],
        [format_currency(invoice['services_total']), ar("الخدمات الإضافية")],
    ]
    cost_table = Table(cost_rows, colWidths=[100 * mm, 60 * mm])
    cost_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#EEEEEE")),
    ]))
    elements.append(cost_table)

    elements.append(Spacer(1, 6))
    total_data = [[format_currency(invoice['total_cost']), ar("التكلفة الإجمالية")]]
    total_table = Table(total_data, colWidths=[100 * mm, 60 * mm])
    total_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 13),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("BACKGROUND", (0, 0), (-1, -1), GOLD),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(total_table)

    elements.append(Paragraph(ar("معلومات الدفع"), section_style))
    payment_rows = [
        [format_currency(invoice['deposit']), ar("العربون المدفوع")],
        [format_currency(max(invoice['remaining'], 0)), ar("المبلغ المتبقي")],
        [ar("مدفوع بالكامل" if invoice['is_fully_paid'] else "قيد السداد"), ar("حالة الدفع")],
    ]
    payment_table = Table(payment_rows, colWidths=[100 * mm, 60 * mm])
    payment_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#EEEEEE")),
    ]))
    elements.append(payment_table)

    elements.append(Spacer(1, 20))
    footer_style = ParagraphStyle(
        "Footer", fontName=_FONT_NAME, fontSize=9, alignment=1, textColor=colors.grey
    )
    elements.append(Paragraph(ar(f"تم إنشاء الفاتورة بتاريخ {datetime.now().strftime('%d/%m/%Y')}"), footer_style))
    elements.append(Paragraph(f"Merci pour votre confiance - {ar('شكراً لثقتكم')}", footer_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer


def generate_reservations_excel(reservations):
    """Generate an Excel workbook listing all reservations."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "الحجوزات"
    ws.sheet_view.rightToLeft = True

    headers = ["رقم الحجز", "اسم العميل", "الهاتف", "التاريخ", "الفترة", "الحالة", "عدد الضيوف", "العربون"]
    ws.append(headers)

    header_fill = PatternFill(start_color="D4AF37", end_color="D4AF37", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    status_labels = {"confirmed": "مؤكدة", "pending": "معلقة", "cancelled": "ملغاة"}
    for r in reservations:
        ws.append([
            r['reservation_number'],
            r['customer_name'],
            r['phone'] or "",
            format_date_ar(r['date']),
            period_label(r['period']),
            status_labels.get(r['status'], r['status']),
            r['guests_count'],
            r['deposit'],
        ])

    thin = Side(border_style="thin", color="DDDDDD")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(horizontal="center")

    for i, col in enumerate(headers, 1):
        ws.column_dimensions[chr(64 + i)].width = 18

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def generate_invoice_excel(invoice):
    """Generate a detailed Excel invoice for a single reservation."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "الفاتورة"
    ws.sheet_view.rightToLeft = True

    r = invoice['reservation']
    bold = Font(bold=True, size=12)
    title_font = Font(bold=True, size=16, color="D4AF37")
    gold_fill = PatternFill(start_color="D4AF37", end_color="D4AF37", fill_type="solid")

    ws.append(["فاتورة حجز رقم " + r['reservation_number']])
    ws["A1"].font = title_font
    ws.append([])
    ws.append(["اسم العميل", r['customer_name']])
    ws.append(["الهاتف", r['phone'] or "-"])
    ws.append(["التاريخ", format_date_ar(r['date'])])
    ws.append(["الفترة", period_label(r['period'])])
    ws.append(["عدد الضيوف", r['guests_count']])
    ws.append([])
    ws.append(["البند", "المبلغ (دج)"])
    for cell in ws[ws.max_row]:
        cell.fill = gold_fill
        cell.font = Font(bold=True, color="FFFFFF")

    ws.append(["سعر القاعة الأساسي", invoice['hall_price']])
    ws.append(["تكلفة الأطباق", invoice['dishes_total']])
    ws.append(["أجرة الشيف", invoice['chef_fee']])
    ws.append(["تكلفة العمال", invoice['workers_total']])
    ws.append(["باقة التصوير", invoice['photography_total']])
    ws.append(["الخدمات الإضافية", invoice['services_total']])
    ws.append(["الإجمالي", invoice['total_cost']])
    ws[f"A{ws.max_row}"].font = bold
    ws[f"B{ws.max_row}"].font = bold
    ws.append(["العربون المدفوع", invoice['deposit']])
    ws.append(["المبلغ المتبقي", max(invoice['remaining'], 0)])

    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 20
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(horizontal="right")

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
