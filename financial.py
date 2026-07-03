"""
Financial module - الحسابات المالية
Cost aggregation engine: hall price + dishes + chef + workers + photography + services
"""
from database import get_connection
from reservations import get_reservation, update_status
from catering import calculate_dishes_total, get_kitchen_costs
from services import calculate_services_total, get_reservation_package


def get_hall_settings():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM hall_settings ORDER BY id LIMIT 1")
        row = cur.fetchone()
        return dict(row) if row else {"morning_price": 80000, "evening_price": 120000, "hall_name": "قاعة الأفراح"}


def update_hall_settings(hall_name, morning_price, evening_price):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM hall_settings ORDER BY id LIMIT 1")
        row = cur.fetchone()
        if row:
            cur.execute(
                "UPDATE hall_settings SET hall_name=?, morning_price=?, evening_price=? WHERE id=?",
                (hall_name, morning_price, evening_price, row["id"])
            )
        else:
            cur.execute(
                "INSERT INTO hall_settings (hall_name, morning_price, evening_price) VALUES (?, ?, ?)",
                (hall_name, morning_price, evening_price)
            )


def get_hall_base_price(period):
    settings = get_hall_settings()
    return settings['morning_price'] if period == 'morning' else settings['evening_price']


def calculate_full_invoice(res_id):
    """Compute the complete cost breakdown for a reservation."""
    reservation = get_reservation(res_id)
    if not reservation:
        return None

    hall_price = get_hall_base_price(reservation['period'])
    dishes_total, dish_list = calculate_dishes_total(res_id, reservation['guests_count'])
    kitchen = get_kitchen_costs(res_id) or {}
    chef_fee = float(kitchen.get('chef_fee') or 0)
    workers_total = float(kitchen.get('workers_count') or 0) * float(kitchen.get('worker_daily_wage') or 0)
    package = get_reservation_package(res_id)
    photography_total = float(package['price']) if package else 0
    services_total, service_list = calculate_services_total(res_id)

    total_cost = hall_price + dishes_total + chef_fee + workers_total + photography_total + services_total
    deposit = float(reservation['deposit'] or 0)
    remaining = total_cost - deposit

    return {
        "reservation": reservation,
        "hall_price": hall_price,
        "dishes_total": dishes_total,
        "dish_list": dish_list,
        "chef_fee": chef_fee,
        "workers_total": workers_total,
        "photography_total": photography_total,
        "photography_package": package,
        "services_total": services_total,
        "service_list": service_list,
        "total_cost": total_cost,
        "deposit": deposit,
        "remaining": remaining,
        "is_fully_paid": remaining <= 0,
    }


def record_payment(res_id, new_deposit_total):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE reservations SET deposit = ? WHERE id = ?", (new_deposit_total, res_id))

    invoice = calculate_full_invoice(res_id)
    if invoice and invoice['is_fully_paid'] and invoice['reservation']['status'] == 'pending':
        update_status(res_id, 'confirmed')
    return invoice
