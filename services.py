"""
Services module - الخدمات الإضافية (photography + additional services)
Data layer only.
"""
from database import get_connection

PACKAGE_TYPE_LABELS = {"video": "فيديو", "photo": "صور", "complete": "كاملة"}


# ---------- Photography Packages ----------

def get_all_packages():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM photography_packages ORDER BY price")
        return [dict(r) for r in cur.fetchall()]


def add_package(name_ar, name_fr, price, ptype):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO photography_packages (name_ar, name_fr, price, type) VALUES (?, ?, ?, ?)",
            (name_ar, name_fr, price, ptype)
        )


def delete_package(package_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM photography_packages WHERE id = ?", (package_id,))


def set_reservation_package(res_id, package_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO reservation_costs (reservation_id, photography_package_id)
            VALUES (?, ?)
            ON CONFLICT(reservation_id) DO UPDATE SET photography_package_id = excluded.photography_package_id
        """, (res_id, package_id))


def get_reservation_package(res_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT p.* FROM reservation_costs rc
            JOIN photography_packages p ON p.id = rc.photography_package_id
            WHERE rc.reservation_id = ?
        """, (res_id,))
        row = cur.fetchone()
        return dict(row) if row else None


# ---------- Additional Services ----------

def get_all_services():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM additional_services ORDER BY name_ar")
        return [dict(r) for r in cur.fetchall()]


def add_service(name_ar, name_fr, price):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO additional_services (name_ar, name_fr, price) VALUES (?, ?, ?)",
            (name_ar, name_fr, price)
        )


def delete_service(service_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM additional_services WHERE id = ?", (service_id,))


def get_reservation_services(res_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.* FROM reservation_services rs
            JOIN additional_services s ON s.id = rs.service_id
            WHERE rs.reservation_id = ?
        """, (res_id,))
        return [dict(r) for r in cur.fetchall()]


def set_reservation_services(res_id, service_ids):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM reservation_services WHERE reservation_id = ?", (res_id,))
        for sid in service_ids:
            cur.execute(
                "INSERT INTO reservation_services (reservation_id, service_id) VALUES (?, ?)",
                (res_id, sid)
            )


def calculate_services_total(res_id):
    services = get_reservation_services(res_id)
    return sum(s['price'] for s in services), services
