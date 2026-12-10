import os
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join("database", "aquarium.db")
SCHEMA_PATH = os.path.join("database", "schema.sql")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_connection()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()

    # Seed a realistic demo user if database is empty so prototype is immediately testable
    cur = conn.execute("SELECT COUNT(*) AS cnt FROM users")
    if cur.fetchone()["cnt"] == 0:
        seed_demo_data(conn)
    conn.close()


def seed_demo_data(conn):
    pw_hash = generate_password_hash("aqua2026")
    cur = conn.execute(
        "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
        ("demo", "demo@aquafeed.local", pw_hash),
    )
    user_id = cur.lastrowid

    # 3 distinct ornamental aquariums
    aq_data = [
        ("Coldwater Goldfish & Koi Display", 240.0, 20.5, 7.3, 8.2, 0.01, "Planted Coldwater Tank"),
        ("Tropical Community Tank", 120.0, 25.0, 6.8, 7.6, 0.02, "Amazonian Community Tank"),
        ("Betta Nano Sanctuary", 30.0, 26.5, 7.0, 7.4, 0.00, "Heated Filtered Nano Tank"),
    ]
    aq_ids = []
    for name, vol, temp, ph, do, nh3, notes in aq_data:
        c = conn.execute(
            """INSERT INTO aquariums
               (user_id, name, tank_volume_l, water_temp_c, ph_level, dissolved_oxygen_mg_l, ammonia_mg_l, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, name, vol, temp, ph, do, nh3, notes),
        )
        aq_ids.append(c.lastrowid)

    # Fish stocks across the 3 aquariums
    stocks_data = [
        (aq_ids[0], "Goldfish", "Carassius auratus", "Ornamental", 4, 38.0, 11.5, 14.0, "Adult", "Healthy", "Sinking Goldfish Pellets", 34.0, 2.0),
        (aq_ids[0], "Koi", "Cyprinus carpio", "Ornamental", 2, 85.0, 16.0, 10.0, "Juvenile", "Healthy", "Wheat-Germ Floating Pellets", 35.0, 3.0),
        (aq_ids[1], "Neon Tetra", "Paracheirodon innesi", "Ornamental", 12, 0.65, 2.8, 7.0, "Adult", "Healthy", "Crushed Micro-Granules", 42.0, 0.5),
        (aq_ids[1], "Guppy", "Poecilia reticulata", "Ornamental", 8, 1.4, 3.8, 5.0, "Young Adult", "Healthy", "Tropical Omnivore Flakes", 40.0, 0.8),
        (aq_ids[1], "Angelfish", "Pterophyllum scalare", "Ornamental", 2, 18.0, 8.5, 9.0, "Juvenile", "Healthy", "High-Protein Tropical Pellets", 44.0, 1.5),
        (aq_ids[2], "Betta", "Betta splendens", "Ornamental", 1, 4.2, 5.8, 8.0, "Adult", "Healthy", "Betta Bio-Gold Pellets", 45.0, 1.2),
    ]
    stock_ids = []
    for row in stocks_data:
        c = conn.execute(
            """INSERT INTO fish_stocks
               (aquarium_id, species_name, scientific_name, species_category, fish_count, avg_body_weight_g,
                avg_length_cm, age_months, growth_stage, health_status, feed_type, feed_protein_pct, feed_size_mm)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            row,
        )
        stock_ids.append(c.lastrowid)

    # Seed growth history (last 3 months) for Goldfish, Angelfish, Betta
    today = datetime.now().date()
    growth_pts = [
        (stock_ids[0], 60, 32.0, 10.4, "Baseline weighing"),
        (stock_ids[0], 30, 35.2, 11.0, "Monthly growth check"),
        (stock_ids[0], 0, 38.0, 11.5, "Current measurement"),
        (stock_ids[4], 60, 11.5, 6.8, "Juvenile introduction"),
        (stock_ids[4], 30, 14.8, 7.7, "Steady fin and body growth"),
        (stock_ids[4], 0, 18.0, 8.5, "Current measurement"),
        (stock_ids[5], 60, 3.6, 5.4, "Post-acclimation check"),
        (stock_ids[5], 30, 3.9, 5.6, "Healthy appetite"),
        (stock_ids[5], 0, 4.2, 5.8, "Current measurement"),
    ]
    for sid, days_ago, wt, ln, note in growth_pts:
        dt = (today - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        conn.execute(
            "INSERT INTO growth_history (fish_stock_id, recorded_date, avg_body_weight_g, avg_length_cm, notes) VALUES (?, ?, ?, ?, ?)",
            (sid, dt, wt, ln, note),
        )

    # Feeding schedules (independent per aquarium)
    schedules = [
        (aq_ids[0], "08:30", "Morning Coldwater Feed", 2.95, "Sinking + Wheat-Germ Pellets"),
        (aq_ids[0], "18:00", "Evening Coldwater Feed", 2.95, "Sinking + Wheat-Germ Pellets"),
        (aq_ids[1], "09:00", "Morning Community Feed", 0.68, "Micro-Granules + Flakes"),
        (aq_ids[1], "19:00", "Evening Community Feed", 0.68, "Micro-Granules + Flakes"),
        (aq_ids[2], "08:00", "Morning Betta Feed", 0.05, "Betta Bio-Gold Pellets (3 pellets)"),
        (aq_ids[2], "20:00", "Evening Betta Feed", 0.05, "Betta Bio-Gold Pellets (3 pellets)"),
    ]
    sched_ids = []
    for aid, tm, lbl, qty, ft in schedules:
        c = conn.execute(
            "INSERT INTO feeding_schedules (aquarium_id, feed_time, label, recommended_qty_g, feed_type) VALUES (?, ?, ?, ?, ?)",
            (aid, tm, lbl, qty, ft),
        )
        sched_ids.append(c.lastrowid)

    # 10 days of realistic historical feeding logs (for Feeding Analysis charts)
    offsets = [
        (0.98, 0.05), (1.02, 0.08), (1.28, 0.55), (0.95, 0.02), (1.00, 0.04),
        (0.72, 0.00), (1.05, 0.12), (1.00, 0.05), (1.22, 0.42), (0.99, 0.03),
    ]
    for d in range(10, 0, -1):
        dt = (today - timedelta(days=d)).strftime("%Y-%m-%d")
        mult, uneaten_ratio = offsets[10 - d]
        # Aquarium 1 (morning + evening)
        conn.execute(
            """INSERT INTO feeding_logs
               (aquarium_id, schedule_id, fed_date, fed_time, recommended_qty_g, actual_qty_g, uneaten_qty_g, observation_source, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'user_entered', ?)""",
            (aq_ids[0], sched_ids[0], dt, "08:35", 2.95, round(2.95 * mult, 2), round(2.95 * uneaten_ratio, 2), "Morning session"),
        )
        conn.execute(
            """INSERT INTO feeding_logs
               (aquarium_id, schedule_id, fed_date, fed_time, recommended_qty_g, actual_qty_g, uneaten_qty_g, observation_source, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'user_entered', ?)""",
            (aq_ids[0], sched_ids[1], dt, "18:05", 2.95, round(2.95 * (2 - mult if d % 3 == 0 else 1.0), 2), round(0.15 if d % 3 == 0 else 0.05, 2), "Evening session"),
        )
        # Aquarium 2
        conn.execute(
            """INSERT INTO feeding_logs
               (aquarium_id, schedule_id, fed_date, fed_time, recommended_qty_g, actual_qty_g, uneaten_qty_g, observation_source, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'user_entered', ?)""",
            (aq_ids[1], sched_ids[2], dt, "09:05", 0.68, round(0.68 * mult, 2), round(0.68 * uneaten_ratio * 0.6, 2), "Community tank morning"),
        )
        # Aquarium 3
        conn.execute(
            """INSERT INTO feeding_logs
               (aquarium_id, schedule_id, fed_date, fed_time, recommended_qty_g, actual_qty_g, uneaten_qty_g, observation_source, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'user_entered', ?)""",
            (aq_ids[2], sched_ids[4], dt, "08:10", 0.05, 0.05 if d != 4 else 0.08, 0.00 if d != 4 else 0.03, "Betta morning pellets"),
        )
    conn.commit()
