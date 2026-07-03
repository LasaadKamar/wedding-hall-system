"""
Validation helpers for booking data
"""
import re


def validate_customer_name(name):
    if not name or not name.strip():
        return False, "الرجاء إدخال اسم العميل"
    if len(name.strip()) < 2:
        return False, "اسم العميل قصير جداً"
    return True, ""


def validate_phone(phone):
    """Phone is optional, but if provided must look like a phone number."""
    if not phone or not phone.strip():
        return True, ""
    cleaned = re.sub(r"[\s\-]", "", phone.strip())
    if not re.fullmatch(r"\+?\d{8,14}", cleaned):
        return False, "رقم الهاتف غير صحيح"
    return True, ""


def validate_guests_count(guests_count):
    try:
        guests_count = int(guests_count)
    except (TypeError, ValueError):
        return False, "عدد الضيوف غير صحيح"
    if guests_count <= 0:
        return False, "عدد الضيوف يجب أن يكون أكبر من صفر"
    return True, ""


def parse_search_date(query):
    """Try to interpret a search query as a date filter.

    Supports 'DD/MM/YYYY', 'MM/YYYY', 'YYYY-MM-DD'. Returns a dict with
    possible keys 'exact' (YYYY-MM-DD) or 'month' (YYYY-MM), or None.
    """
    query = query.strip()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", query)
    if m:
        day, month, year = m.groups()
        return {"exact": f"{int(year):04d}-{int(month):02d}-{int(day):02d}"}
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", query)
    if m:
        month, year = m.groups()
        return {"month": f"{int(year):04d}-{int(month):02d}"}
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", query)
    if m:
        year, month, day = m.groups()
        return {"exact": f"{int(year):04d}-{int(month):02d}-{int(day):02d}"}
    return None
