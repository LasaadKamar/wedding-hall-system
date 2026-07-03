"""
Reservations module - إدارة الحجوزات
Data layer: CRUD, month matrix for the calendar, and search.
"""
import calendar as cal_module
from datetime import date, datetime

from database import get_connection, generate_reservation_number

VALID_STATUSES = ("confirmed", "pending", "cancelled")


def is_slot_taken(conn, res_date, period, exclude_id=None):
    cur = conn.cursor()
    if exclude_id:
        cur.execute(
            "SELECT * FROM reservations WHERE date = ? AND period = ? AND id != ? AND status != 'cancelled'",
            (str(res_date), period, exclude_id)
        )
    else:
        cur.execute(
            "SELECT * FROM reservations WHERE date = ? AND period = ? AND status != 'cancelled'",
            (str(res_date), period)
        )
    row = cur.fetchone()
    return dict(row) if row else None


def check_availability(res_date, period, exclude_id=None):
    """Standalone version of is_slot_taken that opens its own connection."""
    with get_connection() as conn:
        return is_slot_taken(conn, res_date, period, exclude_id=exclude_id)


def create_reservation(customer_name, phone, res_date, period, deposit, guests_count, notes=""):
    with get_connection() as conn:
        conflict = is_slot_taken(conn, res_date, period)
        if conflict:
            return False, f"هذا التاريخ محجوز للعميل {conflict['customer_name']} - رقم #{conflict['reservation_number']}"
        reservation_number = generate_reservation_number(conn)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO reservations
            (reservation_number, customer_name, phone, date, period, status, deposit, guests_count, notes)
            VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)
        """, (reservation_number, customer_name, phone, str(res_date), period, deposit, guests_count, notes))
        new_id = cur.lastrowid
        cur.execute(
            "INSERT INTO reservation_costs (reservation_id, hall_base_price, chef_fee, workers_count, worker_daily_wage) VALUES (?, 0, 0, 0, 0)",
            (new_id,)
        )
        return True, new_id


def update_reservation(res_id, customer_name, phone, res_date, period, deposit, guests_count, notes=""):
    with get_connection() as conn:
        conflict = is_slot_taken(conn, res_date, period, exclude_id=res_id)
        if conflict:
            return False, f"هذا التاريخ محجوز للعميل {conflict['customer_name']} - رقم #{conflict['reservation_number']}"
        cur = conn.cursor()
        cur.execute("""
            UPDATE reservations
            SET customer_name = ?, phone = ?, date = ?, period = ?, deposit = ?, guests_count = ?, notes = ?
            WHERE id = ?
        """, (customer_name, phone, str(res_date), period, deposit, guests_count, notes, res_id))
        return True, "تم التحديث بنجاح"


def delete_reservation(res_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM reservations WHERE id = ?", (res_id,))


def update_status(res_id, status):
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {status}")
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE reservations SET status = ? WHERE id = ?", (status, res_id))


def get_all_reservations(status_filter=None):
    with get_connection() as conn:
        cur = conn.cursor()
        if status_filter and status_filter != "الكل":
            status_map = {"مؤكدة": "confirmed", "معلقة": "pending", "ملغاة": "cancelled"}
            cur.execute(
                "SELECT * FROM reservations WHERE status = ? ORDER BY date DESC",
                (status_map.get(status_filter, status_filter),)
            )
        else:
            cur.execute("SELECT * FROM reservations ORDER BY date DESC")
        return [dict(r) for r in cur.fetchall()]


def get_reservation(res_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM reservations WHERE id = ?", (res_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def get_month_matrix(year, month):
    """Return {date_str: {"morning": row_or_None, "evening": row_or_None}} for a given month."""
    with get_connection() as conn:
        cur = conn.cursor()
        start = f"{year:04d}-{month:02d}-01"
        last_day = cal_module.monthrange(year, month)[1]
        end = f"{year:04d}-{month:02d}-{last_day:02d}"
        cur.execute(
            "SELECT * FROM reservations WHERE date BETWEEN ? AND ? ORDER BY date",
            (start, end)
        )
        matrix = {}
        for row in cur.fetchall():
            r = dict(row)
            matrix.setdefault(r["date"], {"morning": None, "evening": None})
            matrix[r["date"]][r["period"]] = r
        return matrix


def search_reservations(query):
    """Search by customer name, phone, reservation number, or date (DD/MM/YYYY, MM/YYYY, YYYY-MM-DD)."""
    from utils import parse_search_date

    query = (query or "").strip()
    if not query:
        return []

    date_filter = parse_search_date(query)
    with get_connection() as conn:
        cur = conn.cursor()
        if date_filter and "exact" in date_filter:
            cur.execute("SELECT * FROM reservations WHERE date = ? ORDER BY date DESC", (date_filter["exact"],))
        elif date_filter and "month" in date_filter:
            cur.execute("SELECT * FROM reservations WHERE date LIKE ? ORDER BY date DESC", (date_filter["month"] + "-%",))
        else:
            like = f"%{query}%"
            num_query = query.lstrip("#")
            cur.execute("""
                SELECT * FROM reservations
                WHERE customer_name LIKE ? OR phone LIKE ? OR reservation_number LIKE ?
                ORDER BY date DESC
                LIMIT 20
            """, (like, like, f"%{num_query}%"))
        return [dict(r) for r in cur.fetchall()]
