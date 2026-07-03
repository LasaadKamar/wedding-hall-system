"""
Database handler for Wedding Hall Management System
SQLite database with auto-creation, seed data and migrations
"""
import sqlite3
import os
from datetime import datetime
from contextlib import contextmanager

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, "wedding.db")


@contextmanager
def get_connection():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _migrate_reservations_schema(conn):
    """Ensure the reservations table is on the current schema:
    - status CHECK constraint allows 'cancelled'
    - no table-level UNIQUE(date, period) (a cancelled booking must free up
      its slot; that's enforced instead by a partial unique index, see
      _ensure_active_slot_index below)

    SQLite cannot alter a CHECK/UNIQUE constraint in place, so if the
    existing table doesn't already match we rebuild it.

    IMPORTANT: with SQLite's default (non-legacy) ALTER TABLE behavior,
    renaming a table rewrites the FOREIGN KEY clauses of *other* tables that
    reference it, pointing them at the new name. Since we rename the old
    table out of the way and then drop it, that would leave child tables
    (reservation_dishes/services/costs) referencing a table that no longer
    exists. PRAGMA legacy_alter_table disables that rewrite so the child
    tables keep their original "REFERENCES reservations(...)" text, which
    then correctly resolves to the freshly created table of that name.
    """
    cur = conn.cursor()
    cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='reservations'")
    row = cur.fetchone()
    if row is None:
        return
    needs_rebuild = "cancelled" not in row["sql"] or "UNIQUE(date, period)" in row["sql"]
    if not needs_rebuild:
        return

    cur.execute("PRAGMA legacy_alter_table = ON")
    cur.execute("ALTER TABLE reservations RENAME TO reservations_old")
    cur.execute("PRAGMA legacy_alter_table = OFF")
    cur.execute("""
        CREATE TABLE reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation_number TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT,
            date DATE NOT NULL,
            period TEXT NOT NULL CHECK(period IN ('morning', 'evening')),
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('confirmed', 'pending', 'cancelled')),
            deposit REAL DEFAULT 0,
            guests_count INTEGER DEFAULT 0,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        INSERT INTO reservations (id, reservation_number, customer_name, phone, date, period,
                                   status, deposit, guests_count, notes, created_at)
        SELECT id, reservation_number, customer_name, phone, date, period,
               status, deposit, guests_count, notes, created_at
        FROM reservations_old
    """)
    cur.execute("DROP TABLE reservations_old")
    conn.commit()


def _ensure_active_slot_index(conn):
    """A cancelled booking must not block rebooking the same date+period,
    so uniqueness is enforced only among non-cancelled rows."""
    cur = conn.cursor()
    cur.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_reservations_active_slot "
        "ON reservations(date, period) WHERE status != 'cancelled'"
    )
    conn.commit()


_CHILD_TABLES = {
    "reservation_dishes": """
        CREATE TABLE reservation_dishes (
            reservation_id INTEGER NOT NULL,
            dish_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (reservation_id, dish_id),
            FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE,
            FOREIGN KEY (dish_id) REFERENCES dishes(id) ON DELETE CASCADE
        )
    """,
    "reservation_services": """
        CREATE TABLE reservation_services (
            reservation_id INTEGER NOT NULL,
            service_id INTEGER NOT NULL,
            PRIMARY KEY (reservation_id, service_id),
            FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE,
            FOREIGN KEY (service_id) REFERENCES additional_services(id) ON DELETE CASCADE
        )
    """,
    "reservation_costs": """
        CREATE TABLE reservation_costs (
            reservation_id INTEGER PRIMARY KEY,
            hall_base_price REAL DEFAULT 0,
            chef_fee REAL DEFAULT 0,
            workers_count INTEGER DEFAULT 0,
            worker_daily_wage REAL DEFAULT 0,
            photography_package_id INTEGER,
            FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE,
            FOREIGN KEY (photography_package_id) REFERENCES photography_packages(id)
        )
    """,
}


def _repair_orphaned_child_fks(conn):
    """One-time repair for DBs migrated before the legacy_alter_table fix above,
    where child tables were left referencing the dropped 'reservations_old'."""
    cur = conn.cursor()
    for table, create_sql in _CHILD_TABLES.items():
        cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,))
        row = cur.fetchone()
        if row is None or "reservations_old" not in row["sql"]:
            continue
        cur.execute("PRAGMA legacy_alter_table = ON")
        cur.execute(f"ALTER TABLE {table} RENAME TO {table}_broken")
        cur.execute("PRAGMA legacy_alter_table = OFF")
        cur.execute(create_sql)
        cols_cur = conn.execute(f"PRAGMA table_info({table}_broken)")
        cols = [c["name"] for c in cols_cur.fetchall()]
        col_list = ", ".join(cols)
        cur.execute(f"INSERT INTO {table} ({col_list}) SELECT {col_list} FROM {table}_broken")
        cur.execute(f"DROP TABLE {table}_broken")
    conn.commit()


def init_database():
    """Create tables and seed initial data if not present."""
    os.makedirs(DB_DIR, exist_ok=True)
    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation_number TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT,
            date DATE NOT NULL,
            period TEXT NOT NULL CHECK(period IN ('morning', 'evening')),
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('confirmed', 'pending', 'cancelled')),
            deposit REAL DEFAULT 0,
            guests_count INTEGER DEFAULT 0,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS dishes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name_ar TEXT NOT NULL,
            name_fr TEXT,
            cost_per_person REAL NOT NULL DEFAULT 0,
            category TEXT NOT NULL CHECK(category IN ('appetizer', 'main', 'dessert', 'drink'))
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS reservation_dishes (
            reservation_id INTEGER NOT NULL,
            dish_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (reservation_id, dish_id),
            FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE,
            FOREIGN KEY (dish_id) REFERENCES dishes(id) ON DELETE CASCADE
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS photography_packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name_ar TEXT NOT NULL,
            name_fr TEXT,
            price REAL NOT NULL DEFAULT 0,
            type TEXT NOT NULL CHECK(type IN ('video', 'photo', 'complete'))
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS additional_services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name_ar TEXT NOT NULL,
            name_fr TEXT,
            price REAL NOT NULL DEFAULT 0
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS reservation_services (
            reservation_id INTEGER NOT NULL,
            service_id INTEGER NOT NULL,
            PRIMARY KEY (reservation_id, service_id),
            FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE,
            FOREIGN KEY (service_id) REFERENCES additional_services(id) ON DELETE CASCADE
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS reservation_costs (
            reservation_id INTEGER PRIMARY KEY,
            hall_base_price REAL DEFAULT 0,
            chef_fee REAL DEFAULT 0,
            workers_count INTEGER DEFAULT 0,
            worker_daily_wage REAL DEFAULT 0,
            photography_package_id INTEGER,
            FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE,
            FOREIGN KEY (photography_package_id) REFERENCES photography_packages(id)
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS hall_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            morning_price REAL DEFAULT 80000,
            evening_price REAL DEFAULT 120000,
            hall_name TEXT DEFAULT 'قاعة الأفراح الملكية'
        )
        """)

        conn.commit()

        _migrate_reservations_schema(conn)
        _repair_orphaned_child_fks(conn)
        _ensure_active_slot_index(conn)

        # Seed hall settings
        cur.execute("SELECT COUNT(*) as c FROM hall_settings")
        if cur.fetchone()["c"] == 0:
            cur.execute("""
                INSERT INTO hall_settings (morning_price, evening_price, hall_name)
                VALUES (80000, 120000, 'قاعة الأفراح الملكية')
            """)

        # Seed dishes
        cur.execute("SELECT COUNT(*) as c FROM dishes")
        if cur.fetchone()["c"] == 0:
            dishes = [
                ("سلطة مشوية", "Salade Grillée", 150, "appetizer"),
                ("شوربة عدس", "Soupe Lentilles", 100, "appetizer"),
                ("طاجين لحم", "Tajine Viande", 800, "main"),
                ("طاجين دجاج", "Tajine Poulet", 600, "main"),
                ("مشوي مشكل", "Grillades", 900, "main"),
                ("كسكس", "Couscous", 500, "main"),
                ("مقلوبة", "Maqlouba", 700, "main"),
                ("مهلبية", "Mahalabia", 200, "dessert"),
                ("بقلاوة", "Baklava", 250, "dessert"),
                ("عصائر متنوعة", "Jus Assortis", 100, "drink"),
            ]
            cur.executemany(
                "INSERT INTO dishes (name_ar, name_fr, cost_per_person, category) VALUES (?, ?, ?, ?)",
                dishes
            )

        # Seed photography packages
        cur.execute("SELECT COUNT(*) as c FROM photography_packages")
        if cur.fetchone()["c"] == 0:
            packages = [
                ("باقة الفيديو فقط", "Vidéo Only", 25000, "video"),
                ("باقة الصور فقط", "Photo Only", 20000, "photo"),
                ("الباقة الكاملة", "Complète", 40000, "complete"),
            ]
            cur.executemany(
                "INSERT INTO photography_packages (name_ar, name_fr, price, type) VALUES (?, ?, ?, ?)",
                packages
            )

        # Seed additional services
        cur.execute("SELECT COUNT(*) as c FROM additional_services")
        if cur.fetchone()["c"] == 0:
            services = [
                ("دي جي", "DJ", 30000),
                ("زينة كلاسيكية", "Décoration Classique", 15000),
                ("زينة فاخرة", "Décoration Luxe", 35000),
                ("بوفيه عصائر", "Buffet Jus", 8000),
                ("حلويات إضافية", "Sweets Bar", 12000),
                ("آلات موسيقية", "Musiciens", 25000),
                ("عربة كلاسيكية", "Voiture Classique", 20000),
            ]
            cur.executemany(
                "INSERT INTO additional_services (name_ar, name_fr, price) VALUES (?, ?, ?)",
                services
            )

        conn.commit()


def generate_reservation_number(conn):
    """Generate a unique reservation number like WH-2026-0001"""
    year = datetime.now().year
    cur = conn.cursor()
    cur.execute(
        "SELECT COUNT(*) as c FROM reservations WHERE reservation_number LIKE ?",
        (f"WH-{year}-%",)
    )
    count = cur.fetchone()["c"] + 1
    return f"WH-{year}-{count:04d}"
