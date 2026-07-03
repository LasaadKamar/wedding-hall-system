"""
Catering module - المطعم والأطباق
Data layer: dishes catalog CRUD, per-reservation dish selection, kitchen costs.
"""
from database import get_connection


# ---------- Dishes CRUD ----------

def get_all_dishes(category=None):
    with get_connection() as conn:
        cur = conn.cursor()
        if category:
            cur.execute("SELECT * FROM dishes WHERE category = ? ORDER BY name_ar", (category,))
        else:
            cur.execute("SELECT * FROM dishes ORDER BY category, name_ar")
        return [dict(r) for r in cur.fetchall()]


def add_dish(name_ar, name_fr, cost_per_person, category):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO dishes (name_ar, name_fr, cost_per_person, category) VALUES (?, ?, ?, ?)",
            (name_ar, name_fr, cost_per_person, category)
        )


def update_dish(dish_id, name_ar, name_fr, cost_per_person, category):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE dishes SET name_ar=?, name_fr=?, cost_per_person=?, category=? WHERE id=?",
            (name_ar, name_fr, cost_per_person, category, dish_id)
        )


def delete_dish(dish_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM dishes WHERE id = ?", (dish_id,))


# ---------- Reservation <-> Dishes ----------

def get_reservation_dishes(res_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT d.*, rd.quantity FROM reservation_dishes rd
            JOIN dishes d ON d.id = rd.dish_id
            WHERE rd.reservation_id = ?
        """, (res_id,))
        return [dict(r) for r in cur.fetchall()]


def set_reservation_dish(res_id, dish_id, quantity):
    with get_connection() as conn:
        cur = conn.cursor()
        if quantity <= 0:
            cur.execute("DELETE FROM reservation_dishes WHERE reservation_id=? AND dish_id=?", (res_id, dish_id))
        else:
            cur.execute("""
                INSERT INTO reservation_dishes (reservation_id, dish_id, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(reservation_id, dish_id) DO UPDATE SET quantity = excluded.quantity
            """, (res_id, dish_id, quantity))


def get_kitchen_costs(res_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM reservation_costs WHERE reservation_id = ?", (res_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def set_kitchen_costs(res_id, chef_fee, workers_count, worker_daily_wage):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO reservation_costs (reservation_id, chef_fee, workers_count, worker_daily_wage)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(reservation_id) DO UPDATE SET
                chef_fee = excluded.chef_fee,
                workers_count = excluded.workers_count,
                worker_daily_wage = excluded.worker_daily_wage
        """, (res_id, chef_fee, workers_count, worker_daily_wage))


def calculate_dishes_total(res_id, guests_count):
    dishes = get_reservation_dishes(res_id)
    total = 0
    for d in dishes:
        total += d['cost_per_person'] * d['quantity']
    return total, dishes
