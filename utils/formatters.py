"""
Formatting helpers shared across modules
"""
from datetime import datetime, date

PERIOD_LABELS = {"morning": "صباحية", "evening": "مسائية"}
PERIOD_LABELS_FR = {"morning": "Matin", "evening": "Soir"}
STATUS_LABELS = {"confirmed": "مؤكدة", "pending": "معلقة", "cancelled": "ملغاة"}
STATUS_LABELS_FR = {"confirmed": "Confirmé", "pending": "En attente", "cancelled": "Annulé"}

CATEGORY_LABELS = {
    "appetizer": "مقبلات",
    "main": "أطباق رئيسية",
    "dessert": "حلويات",
    "drink": "مشروبات",
}

WEEKDAYS_AR = ["السبت", "الأحد", "الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة"]
WEEKDAYS_SHORT_AR = ["سبت", "أحد", "إثنين", "ثلاثاء", "أربعاء", "خميس", "جمعة"]
MONTHS_AR = [
    "", "يناير", "فبراير", "مارس", "أبريل", "ماي", "يونيو",
    "يوليو", "أوت", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"
]


def format_currency(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        value = 0
    return f"{value:,.0f} دج"


def format_date_ar(d):
    """Format a date as DD/MM/YYYY"""
    if isinstance(d, str):
        try:
            d = datetime.strptime(d, "%Y-%m-%d").date()
        except ValueError:
            return d
    if isinstance(d, (date, datetime)):
        return d.strftime("%d/%m/%Y")
    return str(d)


def format_date_full_ar(d):
    """Format a date as 'الإثنين 15 ديسمبر 2026'"""
    if isinstance(d, str):
        try:
            d = datetime.strptime(d, "%Y-%m-%d").date()
        except ValueError:
            return d
    if not isinstance(d, (date, datetime)):
        return str(d)
    # Python's weekday(): Monday=0..Sunday=6. We want Saturday-first index.
    py_weekday = d.weekday()  # Mon=0 ... Sun=6
    sat_index = (py_weekday + 2) % 7  # Sat=0
    weekday_name = WEEKDAYS_AR[sat_index]
    month_name = MONTHS_AR[d.month]
    return f"{weekday_name} {d.day} {month_name} {d.year}"


def month_label(month):
    return MONTHS_AR[month]


def period_label(period, lang="ar"):
    if lang == "ar":
        return PERIOD_LABELS.get(period, period)
    return PERIOD_LABELS_FR.get(period, period)


def status_label(status, lang="ar"):
    if lang == "ar":
        return STATUS_LABELS.get(status, status)
    return STATUS_LABELS_FR.get(status, status)


def category_label(category):
    return CATEGORY_LABELS.get(category, category)


def status_badge_html(status):
    cls = {
        "confirmed": "wh-badge-confirmed",
        "pending": "wh-badge-pending",
        "cancelled": "wh-badge-cancelled",
    }.get(status, "wh-badge-pending")
    return f'<span class="{cls}">{status_label(status)}</span>'
