-- Intelligent Aquarium Fish Feeding Management System
-- SQLite Database Schema

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS aquariums (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    tank_volume_l REAL NOT NULL,
    water_temp_c REAL NOT NULL DEFAULT 25.0,
    ph_level REAL NOT NULL DEFAULT 7.2,
    dissolved_oxygen_mg_l REAL NOT NULL DEFAULT 7.5,
    ammonia_mg_l REAL NOT NULL DEFAULT 0.0,
    environment_type TEXT NOT NULL DEFAULT 'Freshwater Ornamental Aquarium',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS fish_stocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aquarium_id INTEGER NOT NULL,
    species_name TEXT NOT NULL,
    scientific_name TEXT DEFAULT '',
    species_category TEXT NOT NULL DEFAULT 'Ornamental',
    fish_count INTEGER NOT NULL,
    avg_body_weight_g REAL NOT NULL,
    avg_length_cm REAL NOT NULL DEFAULT 5.0,
    age_months REAL NOT NULL DEFAULT 6.0,
    growth_stage TEXT NOT NULL DEFAULT 'Adult',
    health_status TEXT NOT NULL DEFAULT 'Healthy',
    feed_type TEXT NOT NULL DEFAULT 'Omnivorous Flakes',
    feed_protein_pct REAL NOT NULL DEFAULT 38.0,
    feed_size_mm REAL NOT NULL DEFAULT 1.5,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (aquarium_id) REFERENCES aquariums (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS growth_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fish_stock_id INTEGER NOT NULL,
    recorded_date TEXT NOT NULL,
    avg_body_weight_g REAL NOT NULL,
    avg_length_cm REAL NOT NULL,
    notes TEXT DEFAULT '',
    FOREIGN KEY (fish_stock_id) REFERENCES fish_stocks (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS feeding_schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aquarium_id INTEGER NOT NULL,
    feed_time TEXT NOT NULL, -- HH:MM 24h
    label TEXT NOT NULL DEFAULT 'Daily Feeding',
    recommended_qty_g REAL NOT NULL,
    feed_type TEXT NOT NULL DEFAULT 'Flakes / Micro-Pellets',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (aquarium_id) REFERENCES aquariums (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS feeding_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aquarium_id INTEGER NOT NULL,
    schedule_id INTEGER,
    fed_date TEXT NOT NULL, -- YYYY-MM-DD
    fed_time TEXT NOT NULL, -- HH:MM
    recommended_qty_g REAL NOT NULL,
    actual_qty_g REAL NOT NULL,
    uneaten_qty_g REAL NOT NULL DEFAULT 0.0,
    observation_source TEXT NOT NULL DEFAULT 'user_entered',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (aquarium_id) REFERENCES aquariums (id) ON DELETE CASCADE,
    FOREIGN KEY (schedule_id) REFERENCES feeding_schedules (id) ON DELETE SET NULL
);
