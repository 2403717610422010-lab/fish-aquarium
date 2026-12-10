"""End-to-end integration tests for AquaFeed ML Flask application & recommendation service."""

import os
import sys
sys.path.insert(0, os.path.abspath("."))

from app import app, DOWNLOADABLE_FILES, recommender


def run_tests():
    app.config["TESTING"] = True
    client = app.test_client()

    # 1. Verify processed deliverables exist on disk
    for fname in DOWNLOADABLE_FILES:
        p = os.path.join("data", "processed", fname)
        assert os.path.exists(p), f"Missing processed deliverable: {p}"
        assert os.path.getsize(p) > 0, f"Empty deliverable: {p}"

    # 2. Verify recommender behavior for ornamental vs food-fish
    orn_rec = recommender.recommend({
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
        "feed_type": "Sinking Pellets",
        "feed_protein_pct": 34.0,
        "health_status": "Healthy",
    })
    assert orn_rec["ml_validation_status"] == "ORNAMENTAL_DATA_GAP_DISCLOSED"
    assert 0.5 <= orn_rec["recommended_qty_g_day"] <= 5.0, f"Unexpected goldfish qty: {orn_rec}"

    food_rec = recommender.recommend({
        "species_name": "Catla-Rohu Polyculture",
        "fish_count": 40000,
        "avg_body_weight_g": 500.0,
        "avg_length_cm": 30.0,
        "growth_stage": "Grow-out Adult",
        "water_temp_c": 29.0,
        "ph_level": 8.1,
        "dissolved_oxygen_mg_l": 5.0,
        "ammonia_mg_l": 0.02,
        "tank_volume_l": 50000000.0,
        "feed_type": "DORB",
        "feed_protein_pct": 28.0,
        "health_status": "Healthy",
    })
    assert food_rec["ml_validation_status"] == "VALIDATED_FOOD_FISH"
    assert food_rec["recommended_qty_g_day"] > 10000.0

    # 3. Auth: unauthenticated redirects to login, demo login succeeds
    r = client.get("/")
    assert r.status_code == 302 and "/login" in r.location

    r = client.post("/login", data={"demo_login": "1"}, follow_redirects=True)
    assert r.status_code == 200
    assert b"Aquarium Feeding Overview" in r.data

    # 4. All 9 pages render HTTP 200
    for route in ["/", "/aquariums", "/fish", "/recommend", "/schedule", "/analysis", "/ml-evaluation", "/datasets"]:
        resp = client.get(route)
        assert resp.status_code == 200, f"Route {route} returned {resp.status_code}"

    # 5. Test recommendation POST
    r = client.post("/recommend", data={
        "species_name": "Neon Tetra",
        "fish_count": 10,
        "avg_body_weight_g": 0.6,
        "avg_length_cm": 2.5,
        "growth_stage": "Adult",
        "water_temp_c": 24.0,
        "ph_level": 6.8,
        "dissolved_oxygen_mg_l": 7.5,
        "ammonia_mg_l": 0.0,
        "tank_volume_l": 45.0,
        "feed_type": "Micro-Granules",
        "feed_protein_pct": 42.0,
        "health_status": "Healthy",
    })
    assert r.status_code == 200
    assert b"Neon Tetra" in r.data
    assert b"ORNAMENTAL" in r.data or b"Guideline" in r.data

    # 6. Test downloadable datasets & reports
    for fname in DOWNLOADABLE_FILES:
        resp = client.get(f"/download/{fname}")
        assert resp.status_code == 200, f"Download failed for {fname}"
        resp.close()

    # 7. Test Aquarium & Fish CRUD + Cleanup
    r = client.post("/aquariums/add", data={
        "name": "E2E Test Tank",
        "tank_volume_l": "80",
        "water_temp_c": "25.0",
        "ph_level": "7.0",
        "dissolved_oxygen_mg_l": "7.5",
        "ammonia_mg_l": "0.0",
        "notes": "Automated test",
    }, follow_redirects=True)
    assert r.status_code == 200
    assert b"E2E Test Tank" in r.data

    # Delete the temporary E2E Test Tank so demo DB stays clean
    from database.db import get_connection
    conn = get_connection()
    conn.execute("DELETE FROM aquariums WHERE name = 'E2E Test Tank'")
    conn.commit()
    conn.close()

    print("ALL E2E TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
