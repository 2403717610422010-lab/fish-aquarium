"""
Intelligent Aquarium Fish Feeding Management System Using Machine Learning
Flask Web Application Backend
"""

import json
import os
from datetime import datetime, timedelta
from functools import wraps
import pandas as pd
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_connection, init_db
from services.recommender import FeedRecommender, FOOD_FISH_TRAINED_SPECIES

app = Flask(__name__)
app.secret_key = os.environ.get("AQUA_SECRET_KEY", "aquafeed-ml-prototype-secret-2026")

PROC_DIR = os.path.abspath(os.path.join("data", "processed"))
MODEL_DIR = os.path.abspath("models")

init_db()
recommender = FeedRecommender()

CORE_SUPPORTED_ORNAMENTAL = [
    "Goldfish", "Guppy", "Betta", "Molly", "Koi", "Angelfish", "Neon Tetra",
    "Cardinal Tetra", "Zebra Danio", "Platy", "Swordtail", "Discus",
    "Oscar", "Harlequin Rasbora", "Bronze Corydoras", "Dwarf Gourami",
    "Tiger Barb", "Cherry Barb", "Bristlenose Pleco", "Pearl Gourami",
]

DOWNLOADABLE_FILES = {
    "raw_combined_dataset.csv": "Raw Combined Standardized Dataset (CSV)",
    "cleaned_integrated_dataset.csv": "Cleaned Integrated Genuine Dataset (CSV)",
    "ornamental_fish_dataset.csv": "Ornamental Fish Care Reference Dataset (CSV)",
    "ornamental_data_collection_template.csv": "Ornamental Data Collection Template (CSV)",
    "experimental_feeding_dataset.csv": "Experimental & Farm Food-Fish Dataset (CSV)",
    "synthetic_testing_dataset.csv": "Synthetic Testing Dataset - Isolated (CSV)",
    "data_dictionary.xlsx": "Data Dictionary & Missingness Report (Excel)",
    "source_mapping_report.xlsx": "Source Mapping & Anomaly Reconciliation Report (Excel)",
    "data_quality_report.pdf": "Data Quality & Integration Report (PDF)",
}


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def current_user():
    if "user_id" not in session:
        return None
    conn = get_connection()
    user = conn.execute("SELECT id, username, email, created_at FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    conn.close()
    return user


def compute_aquarium_recommendation(conn, aquarium_row):
    """Aggregate species-level daily recommendations for all fish stocks inside an aquarium."""
    stocks = conn.execute("SELECT * FROM fish_stocks WHERE aquarium_id = ?", (aquarium_row["id"],)).fetchall()
    total_qty = 0.0
    total_fish = 0
    recs = []
    for st in stocks:
        r = recommender.recommend({
            "species_name": st["species_name"],
            "fish_count": st["fish_count"],
            "avg_body_weight_g": st["avg_body_weight_g"],
            "avg_length_cm": st["avg_length_cm"],
            "growth_stage": st["growth_stage"],
            "water_temp_c": aquarium_row["water_temp_c"],
            "ph_level": aquarium_row["ph_level"],
            "dissolved_oxygen_mg_l": aquarium_row["dissolved_oxygen_mg_l"],
            "ammonia_mg_l": aquarium_row["ammonia_mg_l"],
            "tank_volume_l": aquarium_row["tank_volume_l"],
            "feed_type": st["feed_type"],
            "feed_protein_pct": st["feed_protein_pct"],
            "health_status": st["health_status"],
        })
        total_qty += r["recommended_qty_g_day"]
        total_fish += st["fish_count"]
        recs.append({"stock": dict(st), "rec": r})
    return round(total_qty, 2), total_fish, recs


@app.context_processor
def inject_globals():
    return {
        "active_user": current_user(),
        "now_hhmm": datetime.now().strftime("%H:%M"),
        "today_str": datetime.now().strftime("%Y-%m-%d"),
    }


# ==================== AUTH ROUTES ====================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("demo_login") == "1":
            conn = get_connection()
            user = conn.execute("SELECT * FROM users WHERE username = 'demo'").fetchone()
            conn.close()
            if user:
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                flash("Signed in as Demo Aquarist.", "success")
                return redirect(url_for("dashboard"))

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_connection()
        user = conn.execute("SELECT * FROM users WHERE username = ? OR email = ?", (username, username)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if not username or not email or len(password) < 4:
            flash("Please provide a valid username, email, and password (min 4 chars).", "warning")
            return render_template("register.html")
        conn = get_connection()
        try:
            cur = conn.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password)),
            )
            conn.commit()
            session["user_id"] = cur.lastrowid
            session["username"] = username
            flash("Account created! Add your first aquarium to begin.", "success")
            return redirect(url_for("aquariums"))
        except Exception as e:
            flash(f"Registration failed: username or email already exists.", "danger")
        finally:
            conn.close()
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("login"))


# ==================== MODULE 1: DASHBOARD ====================

@app.route("/")
@login_required
def dashboard():
    uid = session["user_id"]
    conn = get_connection()
    aqs = conn.execute("SELECT * FROM aquariums WHERE user_id = ? ORDER BY id", (uid,)).fetchall()
    stocks = conn.execute(
        """SELECT fs.*, a.name AS aquarium_name
           FROM fish_stocks fs
           JOIN aquariums a ON fs.aquarium_id = a.id
           WHERE a.user_id = ?""",
        (uid,),
    ).fetchall()

    total_aquariums = len(aqs)
    total_fish = sum(s["fish_count"] for s in stocks)
    species_count = len({s["species_name"] for s in stocks})

    aq_summaries = []
    total_daily_rec = 0.0
    for aq in aqs:
        rec_g, pop, _ = compute_aquarium_recommendation(conn, aq)
        total_daily_rec += rec_g
        aq_summaries.append({
            "id": aq["id"],
            "name": aq["name"],
            "volume_l": aq["tank_volume_l"],
            "temp_c": aq["water_temp_c"],
            "ph": aq["ph_level"],
            "fish_count": pop,
            "daily_rec_g": rec_g,
        })

    schedules = conn.execute(
        """SELECT sc.*, a.name AS aquarium_name
           FROM feeding_schedules sc
           JOIN aquariums a ON sc.aquarium_id = a.id
           WHERE a.user_id = ? AND sc.is_active = 1
           ORDER BY sc.feed_time ASC""",
        (uid,),
    ).fetchall()

    recent_logs = conn.execute(
        """SELECT fl.*, a.name AS aquarium_name
           FROM feeding_logs fl
           JOIN aquariums a ON fl.aquarium_id = a.id
           WHERE a.user_id = ?
           ORDER BY fl.fed_date DESC, fl.fed_time DESC
           LIMIT 10""",
        (uid,),
    ).fetchall()

    # Chart data: last 10 days daily totals across all user aquariums
    daily_chart = conn.execute(
        """SELECT fl.fed_date,
                  ROUND(SUM(fl.recommended_qty_g), 2) AS rec_g,
                  ROUND(SUM(fl.actual_qty_g), 2) AS act_g,
                  ROUND(SUM(fl.uneaten_qty_g), 2) AS uneaten_g
           FROM feeding_logs fl
           JOIN aquariums a ON fl.aquarium_id = a.id
           WHERE a.user_id = ?
           GROUP BY fl.fed_date
           ORDER BY fl.fed_date ASC
           LIMIT 14""",
        (uid,),
    ).fetchall()

    conn.close()
    return render_template(
        "dashboard.html",
        total_aquariums=total_aquariums,
        total_fish=total_fish,
        species_count=species_count,
        total_daily_rec=round(total_daily_rec, 2),
        aq_summaries=aq_summaries,
        schedules=schedules,
        recent_logs=recent_logs,
        daily_chart=[dict(r) for r in daily_chart],
    )


# ==================== MODULE 2: MULTI-AQUARIUM MANAGEMENT ====================

@app.route("/aquariums")
@login_required
def aquariums():
    uid = session["user_id"]
    conn = get_connection()
    aqs = conn.execute("SELECT * FROM aquariums WHERE user_id = ? ORDER BY id", (uid,)).fetchall()
    enriched = []
    for aq in aqs:
        rec_g, pop, stock_recs = compute_aquarium_recommendation(conn, aq)
        scheds = conn.execute("SELECT * FROM feeding_schedules WHERE aquarium_id = ? ORDER BY feed_time", (aq["id"],)).fetchall()
        logs_cnt = conn.execute("SELECT COUNT(*) AS c FROM feeding_logs WHERE aquarium_id = ?", (aq["id"],)).fetchone()["c"]
        enriched.append({
            "aq": dict(aq),
            "daily_rec_g": rec_g,
            "fish_count": pop,
            "species_list": [sr["stock"]["species_name"] for sr in stock_recs],
            "stocks": [sr["stock"] for sr in stock_recs],
            "schedules": [dict(s) for s in scheds],
            "logs_count": logs_cnt,
        })
    conn.close()
    return render_template("aquariums.html", aquariums=enriched)


@app.route("/aquariums/add", methods=["POST"])
@login_required
def add_aquarium():
    uid = session["user_id"]
    conn = get_connection()
    conn.execute(
        """INSERT INTO aquariums
           (user_id, name, tank_volume_l, water_temp_c, ph_level, dissolved_oxygen_mg_l, ammonia_mg_l, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            uid,
            request.form.get("name", "New Aquarium").strip(),
            float(request.form.get("tank_volume_l", 60)),
            float(request.form.get("water_temp_c", 25.0)),
            float(request.form.get("ph_level", 7.0)),
            float(request.form.get("dissolved_oxygen_mg_l", 7.5)),
            float(request.form.get("ammonia_mg_l", 0.0)),
            request.form.get("notes", "").strip(),
        ),
    )
    conn.commit()
    conn.close()
    flash("Aquarium added successfully.", "success")
    return redirect(url_for("aquariums"))


@app.route("/aquariums/<int:aq_id>/edit", methods=["POST"])
@login_required
def edit_aquarium(aq_id):
    uid = session["user_id"]
    conn = get_connection()
    conn.execute(
        """UPDATE aquariums
           SET name=?, tank_volume_l=?, water_temp_c=?, ph_level=?, dissolved_oxygen_mg_l=?, ammonia_mg_l=?, notes=?
           WHERE id=? AND user_id=?""",
        (
            request.form.get("name", "").strip(),
            float(request.form.get("tank_volume_l", 60)),
            float(request.form.get("water_temp_c", 25.0)),
            float(request.form.get("ph_level", 7.0)),
            float(request.form.get("dissolved_oxygen_mg_l", 7.5)),
            float(request.form.get("ammonia_mg_l", 0.0)),
            request.form.get("notes", "").strip(),
            aq_id,
            uid,
        ),
    )
    conn.commit()
    conn.close()
    flash("Aquarium details updated.", "success")
    return redirect(url_for("aquariums"))


@app.route("/aquariums/<int:aq_id>/delete", methods=["POST"])
@login_required
def delete_aquarium(aq_id):
    uid = session["user_id"]
    conn = get_connection()
    conn.execute("DELETE FROM aquariums WHERE id = ? AND user_id = ?", (aq_id, uid))
    conn.commit()
    conn.close()
    flash("Aquarium removed.", "info")
    return redirect(url_for("aquariums"))


# ==================== MODULE 3: FISH MANAGEMENT ====================

@app.route("/fish")
@login_required
def fish_management():
    uid = session["user_id"]
    conn = get_connection()
    aqs = conn.execute("SELECT * FROM aquariums WHERE user_id = ? ORDER BY id", (uid,)).fetchall()
    stocks = conn.execute(
        """SELECT fs.*, a.name AS aquarium_name, a.water_temp_c, a.ph_level, a.tank_volume_l
           FROM fish_stocks fs
           JOIN aquariums a ON fs.aquarium_id = a.id
           WHERE a.user_id = ?
           ORDER BY a.id, fs.species_name""",
        (uid,),
    ).fetchall()

    enriched_stocks = []
    for st in stocks:
        ref = recommender.get_species_reference(st["species_name"])
        hist = conn.execute(
            "SELECT * FROM growth_history WHERE fish_stock_id = ? ORDER BY recorded_date ASC",
            (st["id"],),
        ).fetchall()
        enriched_stocks.append({
            "stock": dict(st),
            "image": recommender.get_species_image(st["species_name"]),
            "ref": ref,
            "history": [dict(h) for h in hist],
        })
    conn.close()
    return render_template(
        "fish.html",
        aquariums=[dict(a) for a in aqs],
        stocks=enriched_stocks,
        species_options=CORE_SUPPORTED_ORNAMENTAL + sorted(FOOD_FISH_TRAINED_SPECIES),
        all_fishbase_species=recommender.all_ornamental_list[:60],
    )


@app.route("/fish/add", methods=["POST"])
@login_required
def add_fish():
    uid = session["user_id"]
    aq_id = int(request.form.get("aquarium_id"))
    conn = get_connection()
    own = conn.execute("SELECT id FROM aquariums WHERE id = ? AND user_id = ?", (aq_id, uid)).fetchone()
    if not own:
        conn.close()
        flash("Unauthorized aquarium.", "danger")
        return redirect(url_for("fish_management"))

    sp = request.form.get("species_name", "Goldfish").strip()
    ref = recommender.get_species_reference(sp)
    sci = ref["scientific_name"] if ref else request.form.get("scientific_name", sp)
    cat = "Food-Fish" if sp in FOOD_FISH_TRAINED_SPECIES else "Ornamental"
    wt = float(request.form.get("avg_body_weight_g", 5.0))
    ln = float(request.form.get("avg_length_cm", 4.0))

    cur = conn.execute(
        """INSERT INTO fish_stocks
           (aquarium_id, species_name, scientific_name, species_category, fish_count, avg_body_weight_g,
            avg_length_cm, age_months, growth_stage, health_status, feed_type, feed_protein_pct, feed_size_mm)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            aq_id, sp, sci, cat,
            int(request.form.get("fish_count", 1)),
            wt, ln,
            float(request.form.get("age_months", 6.0)),
            request.form.get("growth_stage", "Adult"),
            request.form.get("health_status", "Healthy"),
            request.form.get("feed_type", "Omnivorous Flakes"),
            float(request.form.get("feed_protein_pct", 38.0)),
            float(request.form.get("feed_size_mm", 1.0)),
        ),
    )
    conn.execute(
        "INSERT INTO growth_history (fish_stock_id, recorded_date, avg_body_weight_g, avg_length_cm, notes) VALUES (?, ?, ?, ?, ?)",
        (cur.lastrowid, datetime.now().strftime("%Y-%m-%d"), wt, ln, "Initial stock entry"),
    )
    conn.commit()
    conn.close()
    flash(f"Added {sp} to aquarium.", "success")
    return redirect(url_for("fish_management"))


@app.route("/fish/<int:stock_id>/growth", methods=["POST"])
@login_required
def update_fish_growth(stock_id):
    uid = session["user_id"]
    conn = get_connection()
    row = conn.execute(
        """SELECT fs.id FROM fish_stocks fs
           JOIN aquariums a ON fs.aquarium_id = a.id
           WHERE fs.id = ? AND a.user_id = ?""",
        (stock_id, uid),
    ).fetchone()
    if not row:
        conn.close()
        flash("Stock not found.", "danger")
        return redirect(url_for("fish_management"))

    wt = float(request.form.get("avg_body_weight_g"))
    ln = float(request.form.get("avg_length_cm"))
    cnt = int(request.form.get("fish_count"))
    stage = request.form.get("growth_stage")
    health = request.form.get("health_status")
    notes = request.form.get("notes", "Periodic growth update").strip()

    conn.execute(
        """UPDATE fish_stocks
           SET fish_count=?, avg_body_weight_g=?, avg_length_cm=?, growth_stage=?, health_status=?, updated_at=datetime('now')
           WHERE id=?""",
        (cnt, wt, ln, stage, health, stock_id),
    )
    conn.execute(
        "INSERT INTO growth_history (fish_stock_id, recorded_date, avg_body_weight_g, avg_length_cm, notes) VALUES (?, ?, ?, ?, ?)",
        (stock_id, datetime.now().strftime("%Y-%m-%d"), wt, ln, notes),
    )
    conn.commit()
    conn.close()
    flash("Fish growth measurement updated and logged to history.", "success")
    return redirect(url_for("fish_management"))


@app.route("/fish/<int:stock_id>/delete", methods=["POST"])
@login_required
def delete_fish(stock_id):
    uid = session["user_id"]
    conn = get_connection()
    conn.execute(
        """DELETE FROM fish_stocks
           WHERE id = ? AND aquarium_id IN (SELECT id FROM aquariums WHERE user_id = ?)""",
        (stock_id, uid),
    )
    conn.commit()
    conn.close()
    flash("Fish stock deleted.", "info")
    return redirect(url_for("fish_management"))


# ==================== MODULES 4 & 5: FEED RECOMMENDATION ====================

@app.route("/recommend", methods=["GET", "POST"])
@login_required
def recommend():
    uid = session["user_id"]
    conn = get_connection()
    stocks = conn.execute(
        """SELECT fs.*, a.name AS aquarium_name, a.tank_volume_l, a.water_temp_c,
                  a.ph_level, a.dissolved_oxygen_mg_l, a.ammonia_mg_l
           FROM fish_stocks fs
           JOIN aquariums a ON fs.aquarium_id = a.id
           WHERE a.user_id = ?""",
        (uid,),
    ).fetchall()
    conn.close()

    result = None
    form_data = {
        "species_name": "Goldfish",
        "fish_count": 4,
        "avg_body_weight_g": 35.0,
        "avg_length_cm": 11.0,
        "growth_stage": "Adult",
        "water_temp_c": 21.0,
        "ph_level": 7.2,
        "dissolved_oxygen_mg_l": 7.8,
        "ammonia_mg_l": 0.01,
        "tank_volume_l": 150.0,
        "feed_type": "Sinking Goldfish Pellets",
        "feed_protein_pct": 34.0,
        "health_status": "Healthy",
    }

    if request.method == "POST":
        stock_id = request.form.get("stock_id")
        if stock_id and request.form.get("load_stock") == "1":
            match = next((dict(s) for s in stocks if str(s["id"]) == str(stock_id)), None)
            if match:
                form_data.update({
                    "species_name": match["species_name"],
                    "fish_count": match["fish_count"],
                    "avg_body_weight_g": match["avg_body_weight_g"],
                    "avg_length_cm": match["avg_length_cm"],
                    "growth_stage": match["growth_stage"],
                    "water_temp_c": match["water_temp_c"],
                    "ph_level": match["ph_level"],
                    "dissolved_oxygen_mg_l": match["dissolved_oxygen_mg_l"],
                    "ammonia_mg_l": match["ammonia_mg_l"],
                    "tank_volume_l": match["tank_volume_l"],
                    "feed_type": match["feed_type"],
                    "feed_protein_pct": match["feed_protein_pct"],
                    "health_status": match["health_status"],
                })
                result = recommender.recommend(form_data)
        else:
            form_data.update({
                "species_name": request.form.get("species_name", "Goldfish"),
                "fish_count": int(request.form.get("fish_count", 1)),
                "avg_body_weight_g": float(request.form.get("avg_body_weight_g", 10.0)),
                "avg_length_cm": float(request.form.get("avg_length_cm", 5.0)),
                "growth_stage": request.form.get("growth_stage", "Adult"),
                "water_temp_c": float(request.form.get("water_temp_c", 24.0)),
                "ph_level": float(request.form.get("ph_level", 7.2)),
                "dissolved_oxygen_mg_l": float(request.form.get("dissolved_oxygen_mg_l", 7.5)),
                "ammonia_mg_l": float(request.form.get("ammonia_mg_l", 0.0)),
                "tank_volume_l": float(request.form.get("tank_volume_l", 75.0)),
                "feed_type": request.form.get("feed_type", "Omnivorous Flakes"),
                "feed_protein_pct": float(request.form.get("feed_protein_pct", 38.0)),
                "health_status": request.form.get("health_status", "Healthy"),
            })
            result = recommender.recommend(form_data)
    elif stocks:
        # Default preview for first stock
        s0 = dict(stocks[0])
        form_data.update({
            "species_name": s0["species_name"],
            "fish_count": s0["fish_count"],
            "avg_body_weight_g": s0["avg_body_weight_g"],
            "avg_length_cm": s0["avg_length_cm"],
            "growth_stage": s0["growth_stage"],
            "water_temp_c": s0["water_temp_c"],
            "ph_level": s0["ph_level"],
            "dissolved_oxygen_mg_l": s0["dissolved_oxygen_mg_l"],
            "ammonia_mg_l": s0["ammonia_mg_l"],
            "tank_volume_l": s0["tank_volume_l"],
            "feed_type": s0["feed_type"],
            "feed_protein_pct": s0["feed_protein_pct"],
            "health_status": s0["health_status"],
        })
        result = recommender.recommend(form_data)

    return render_template(
        "recommend.html",
        stocks=[dict(s) for s in stocks],
        form_data=form_data,
        result=result,
        species_options=CORE_SUPPORTED_ORNAMENTAL + sorted(FOOD_FISH_TRAINED_SPECIES),
    )


@app.route("/api/species-ref/<species_name>")
@login_required
def api_species_ref(species_name):
    ref = recommender.get_species_reference(species_name)
    return jsonify(ref or {"common_name": species_name, "note": "No FishBase record matched"})


# ==================== MODULE 6: FEEDING SCHEDULE ====================

@app.route("/schedule")
@login_required
def feeding_schedule():
    uid = session["user_id"]
    conn = get_connection()
    aqs = conn.execute("SELECT * FROM aquariums WHERE user_id = ? ORDER BY id", (uid,)).fetchall()
    schedules = conn.execute(
        """SELECT sc.*, a.name AS aquarium_name
           FROM feeding_schedules sc
           JOIN aquariums a ON sc.aquarium_id = a.id
           WHERE a.user_id = ?
           ORDER BY sc.feed_time ASC""",
        (uid,),
    ).fetchall()

    today = datetime.now().strftime("%Y-%m-%d")
    now_hm = datetime.now().strftime("%H:%M")
    completed_today_ids = {
        r["schedule_id"]
        for r in conn.execute(
            "SELECT schedule_id FROM feeding_logs WHERE fed_date = ? AND schedule_id IS NOT NULL",
            (today,),
        ).fetchall()
    }

    due_reminders = []
    enriched_scheds = []
    for sc in schedules:
        d = dict(sc)
        d["completed_today"] = sc["id"] in completed_today_ids
        is_due = sc["is_active"] == 1 and not d["completed_today"] and sc["feed_time"] <= now_hm
        d["is_due"] = is_due
        if is_due:
            due_reminders.append(d)
        enriched_scheds.append(d)

    conn.close()
    return render_template(
        "schedule.html",
        aquariums=[dict(a) for a in aqs],
        schedules=enriched_scheds,
        due_reminders=due_reminders,
    )


@app.route("/schedule/add", methods=["POST"])
@login_required
def add_schedule():
    uid = session["user_id"]
    aq_id = int(request.form.get("aquarium_id"))
    conn = get_connection()
    own = conn.execute("SELECT id FROM aquariums WHERE id = ? AND user_id = ?", (aq_id, uid)).fetchone()
    if own:
        conn.execute(
            """INSERT INTO feeding_schedules (aquarium_id, feed_time, label, recommended_qty_g, feed_type)
               VALUES (?, ?, ?, ?, ?)""",
            (
                aq_id,
                request.form.get("feed_time", "08:00"),
                request.form.get("label", "Daily Feeding").strip(),
                float(request.form.get("recommended_qty_g", 1.0)),
                request.form.get("feed_type", "Flakes / Pellets").strip(),
            ),
        )
        conn.commit()
        flash("Feeding schedule created.", "success")
    conn.close()
    return redirect(url_for("feeding_schedule"))


@app.route("/schedule/<int:sched_id>/complete", methods=["POST"])
@login_required
def complete_schedule(sched_id):
    uid = session["user_id"]
    conn = get_connection()
    sc = conn.execute(
        """SELECT sc.* FROM feeding_schedules sc
           JOIN aquariums a ON sc.aquarium_id = a.id
           WHERE sc.id = ? AND a.user_id = ?""",
        (sched_id, uid),
    ).fetchone()
    if sc:
        actual = float(request.form.get("actual_qty_g", sc["recommended_qty_g"]))
        uneaten = float(request.form.get("uneaten_qty_g", 0.0))
        notes = request.form.get("notes", "Completed scheduled feeding").strip()
        conn.execute(
            """INSERT INTO feeding_logs
               (aquarium_id, schedule_id, fed_date, fed_time, recommended_qty_g, actual_qty_g, uneaten_qty_g, observation_source, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'user_entered', ?)""",
            (
                sc["aquarium_id"],
                sc["id"],
                datetime.now().strftime("%Y-%m-%d"),
                datetime.now().strftime("%H:%M"),
                sc["recommended_qty_g"],
                actual,
                uneaten,
                notes,
            ),
        )
        conn.commit()
        flash("Feeding logged! Uneaten quantity recorded as user-entered observation.", "success")
    conn.close()
    return redirect(url_for("feeding_schedule"))


@app.route("/schedule/<int:sched_id>/delete", methods=["POST"])
@login_required
def delete_schedule(sched_id):
    uid = session["user_id"]
    conn = get_connection()
    conn.execute(
        "DELETE FROM feeding_schedules WHERE id = ? AND aquarium_id IN (SELECT id FROM aquariums WHERE user_id = ?)",
        (sched_id, uid),
    )
    conn.commit()
    conn.close()
    flash("Schedule deleted.", "info")
    return redirect(url_for("feeding_schedule"))


# ==================== MODULES 7 & 8: FEEDING ANALYSIS & ANALYTICS ====================

@app.route("/analysis")
@login_required
def feeding_analysis():
    uid = session["user_id"]
    period = request.args.get("period", "daily")
    aq_filter = request.args.get("aquarium_id", "all")

    conn = get_connection()
    aqs = conn.execute("SELECT * FROM aquariums WHERE user_id = ? ORDER BY id", (uid,)).fetchall()

    where_extra = ""
    params = [uid]
    if aq_filter != "all" and aq_filter.isdigit():
        where_extra = " AND a.id = ?"
        params.append(int(aq_filter))

    logs = conn.execute(
        f"""SELECT fl.*, a.name AS aquarium_name
            FROM feeding_logs fl
            JOIN aquariums a ON fl.aquarium_id = a.id
            WHERE a.user_id = ? {where_extra}
            ORDER BY fl.fed_date DESC, fl.fed_time DESC""",
        params,
    ).fetchall()

    # Aggregate into Daily / Weekly / Monthly reports
    df_logs = pd.DataFrame([dict(r) for r in logs])
    report_rows = []
    daily_series = []
    if not df_logs.empty:
        df_logs["dt"] = pd.to_datetime(df_logs["fed_date"])
        if period == "weekly":
            df_logs["bucket"] = df_logs["dt"].dt.to_period("W").astype(str)
        elif period == "monthly":
            df_logs["bucket"] = df_logs["dt"].dt.to_period("M").astype(str)
        else:
            df_logs["bucket"] = df_logs["fed_date"]

        grp = df_logs.groupby("bucket", as_index=False).agg(
            sessions=("id", "count"),
            recommended_g=("recommended_qty_g", "sum"),
            actual_g=("actual_qty_g", "sum"),
            uneaten_g=("uneaten_qty_g", "sum"),
        ).sort_values("bucket")

        for _, row in grp.iterrows():
            rec = float(row["recommended_g"])
            act = float(row["actual_g"])
            un = float(row["uneaten_g"])
            ratio = (act / rec) if rec > 0 else 1.0
            un_pct = (un / act * 100.0) if act > 0 else 0.0
            if ratio > 1.15 or un_pct > 15.0:
                status = "Overfeeding Warning"
            elif ratio < 0.85:
                status = "Underfeeding Warning"
            else:
                status = "Optimal"
            report_rows.append({
                "period": row["bucket"],
                "sessions": int(row["sessions"]),
                "recommended_g": round(rec, 2),
                "actual_g": round(act, 2),
                "uneaten_g": round(un, 2),
                "uneaten_pct": round(un_pct, 1),
                "status": status,
            })
        daily_series = report_rows

    # Aquarium-wise comparison
    aq_comp = conn.execute(
        """SELECT a.name AS aquarium_name,
                  ROUND(COALESCE(SUM(fl.recommended_qty_g), 0), 2) AS rec_g,
                  ROUND(COALESCE(SUM(fl.actual_qty_g), 0), 2) AS act_g,
                  ROUND(COALESCE(SUM(fl.uneaten_qty_g), 0), 2) AS uneaten_g,
                  COUNT(fl.id) AS sessions
           FROM aquariums a
           LEFT JOIN feeding_logs fl ON a.id = fl.aquarium_id
           WHERE a.user_id = ?
           GROUP BY a.id, a.name""",
        (uid,),
    ).fetchall()

    # Growth history over time across user's fish stocks
    growth_rows = conn.execute(
        """SELECT gh.recorded_date, gh.avg_body_weight_g, gh.avg_length_cm, fs.species_name, a.name AS aquarium_name
           FROM growth_history gh
           JOIN fish_stocks fs ON gh.fish_stock_id = fs.id
           JOIN aquariums a ON fs.aquarium_id = a.id
           WHERE a.user_id = ?
           ORDER BY gh.recorded_date ASC""",
        (uid,),
    ).fetchall()

    conn.close()
    return render_template(
        "analysis.html",
        aquariums=[dict(a) for a in aqs],
        aq_filter=aq_filter,
        period=period,
        report_rows=list(reversed(report_rows)),
        chart_series=daily_series,
        aq_comparison=[dict(r) for r in aq_comp],
        growth_rows=[dict(r) for r in growth_rows],
        recent_logs=[dict(r) for r in logs[:30]],
    )


@app.route("/analysis/log", methods=["POST"])
@login_required
def log_manual_feeding():
    uid = session["user_id"]
    aq_id = int(request.form.get("aquarium_id"))
    conn = get_connection()
    aq = conn.execute("SELECT * FROM aquariums WHERE id = ? AND user_id = ?", (aq_id, uid)).fetchone()
    if aq:
        rec_g, _, _ = compute_aquarium_recommendation(conn, aq)
        conn.execute(
            """INSERT INTO feeding_logs
               (aquarium_id, fed_date, fed_time, recommended_qty_g, actual_qty_g, uneaten_qty_g, observation_source, notes)
               VALUES (?, ?, ?, ?, ?, ?, 'user_entered', ?)""",
            (
                aq_id,
                request.form.get("fed_date", datetime.now().strftime("%Y-%m-%d")),
                request.form.get("fed_time", datetime.now().strftime("%H:%M")),
                rec_g,
                float(request.form.get("actual_qty_g", rec_g)),
                float(request.form.get("uneaten_qty_g", 0.0)),
                request.form.get("notes", "Manual feeding log").strip(),
            ),
        )
        conn.commit()
        flash("Feeding event recorded.", "success")
    conn.close()
    return redirect(url_for("feeding_analysis"))


# ==================== PAGE 8: ML MODEL EVALUATION ====================

@app.route("/ml-evaluation")
@login_required
def ml_evaluation():
    with open(os.path.join(MODEL_DIR, "model_evaluation.json"), "r", encoding="utf-8") as f:
        eval_data = json.load(f)
    return render_template("ml_evaluation.html", eval_data=eval_data)


# ==================== PAGE 9: DATASET INFORMATION & DOWNLOADS ====================

@app.route("/datasets")
@login_required
def datasets_info():
    with open(os.path.join(PROC_DIR, "pipeline_summary.json"), "r", encoding="utf-8") as f:
        summary = json.load(f)

    files_meta = []
    for fname, label in DOWNLOADABLE_FILES.items():
        fpath = os.path.join(PROC_DIR, fname)
        size_kb = round(os.path.getsize(fpath) / 1024.0, 1) if os.path.exists(fpath) else 0
        files_meta.append({"filename": fname, "label": label, "size_kb": size_kb, "exists": os.path.exists(fpath)})

    # Preview 10 synthetic testing rows separately (demonstrating strict isolation)
    syn_preview = []
    syn_path = os.path.join(PROC_DIR, "synthetic_testing_dataset.csv")
    if os.path.exists(syn_path):
        syn_df = pd.read_csv(syn_path).head(8)
        syn_preview = syn_df[[
            "Record ID", "Fish Species", "Fish Count", "Average Body Weight (g)",
            "Water Temperature (°C)", "Recommended Feed Quantity (g/day)",
            "Recommended Feeding Frequency (times/day)", "Data Type"
        ]].to_dict(orient="records")

    return render_template(
        "datasets.html",
        summary=summary,
        files_meta=files_meta,
        syn_preview=syn_preview,
    )


@app.route("/download/<path:filename>")
@login_required
def download_dataset(filename):
    if filename not in DOWNLOADABLE_FILES:
        flash("Requested file is not in the approved downloadable list.", "danger")
        return redirect(url_for("datasets_info"))
    return send_from_directory(PROC_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
