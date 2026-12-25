"""
Tests for Reel-to-Itinerary schemas, 2-opt walking route optimizer,
KML XML export, SSE extraction endpoint, URL parsing, and offline fallback.
"""
import json
import xml.etree.ElementTree as ET

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.reel_routes import router as reel_router
from app.api.reel_schemas import ReelExtractRequest, ReelExtractResponse
from app.tools.reel_itinerary_tools import (
    detect_social_platform,
    extract_itinerary_from_reel,
    extract_reel_urls,
)
from app.tools.route_optimizer_tools import (
    build_optimized_day,
    format_date_il,
    generate_kml,
    haversine_km,
    optimize_stop_order,
    total_route_distance_km,
)


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(reel_router, prefix="/api")
    return TestClient(app)


def test_schema_validation_accepts_public_url_and_rejects_bad_scheme():
    req = ReelExtractRequest(url="https://www.instagram.com/reel/C9xyz123/", currency="ILS", locale="he")
    assert req.currency == "ILS"
    with pytest.raises(ValidationError):
        ReelExtractRequest(url="ftp://invalid.example/video")
    with pytest.raises(ValidationError):
        ReelExtractRequest(url="not-a-url")


def test_url_platform_detection_and_text_extraction():
    assert detect_social_platform("https://vm.tiktok.com/ZM12345/") == "tiktok"
    assert detect_social_platform("https://www.instagram.com/reel/AbCdEf/") == "instagram_reel"
    assert detect_social_platform("https://youtube.com/shorts/xyz789") == "youtube_short"
    assert detect_social_platform("https://youtu.be/xyz789") == "youtube_short"
    assert detect_social_platform("https://example.com/page") == "unknown"

    msg = "Check this https://www.instagram.com/reel/ABC/ and https://vm.tiktok.com/ZMQ/"
    urls = extract_reel_urls(msg)
    assert len(urls) == 2
    assert "instagram.com/reel/ABC/" in urls[0]
    assert "tiktok.com/ZMQ/" in urls[1]


def test_two_opt_optimizer_reduces_zigzag_distance():
    zigzag_stops = [
        {"id": "a", "name": "Point A", "lat": 41.8900, "lng": 12.4700},
        {"id": "b", "name": "Point B", "lat": 41.9100, "lng": 12.5000},
        {"id": "c", "name": "Point C", "lat": 41.8910, "lng": 12.4720},
        {"id": "d", "name": "Point D", "lat": 41.9080, "lng": 12.4980},
    ]
    orig_dist = total_route_distance_km(zigzag_stops)
    optimized = optimize_stop_order(zigzag_stops)
    opt_dist = total_route_distance_km(optimized)
    assert len(optimized) == 4
    assert opt_dist < orig_dist
    assert haversine_km(41.89, 12.47, 41.89, 12.47) == 0.0


def test_meal_aware_schedule_and_dd_mm_yyyy_header():
    assert format_date_il("2026-05-14") == "14/05/2026"
    assert format_date_il("14/05/2026") == "14/05/2026"
    stops = [
        {"id": "s1", "name": "Museum", "name_he": "מוזיאון", "category": "sight", "lat": 48.8606, "lng": 2.3376, "duration_minutes": 60, "estimated_cost_usd": 20},
        {"id": "s2", "name": "Bistro", "name_he": "ביסטרו", "category": "restaurant", "lat": 48.8610, "lng": 2.3380, "duration_minutes": 60, "estimated_cost_usd": 35},
    ]
    day = build_optimized_day("Paris", stops, trip_date="2026-05-14", currency="EUR")
    assert day["date_formatted"] == "14/05/2026"
    assert day["currency"] == "EUR"
    assert day["stops"][1]["start_time"] == "12:30"
    assert day["stops"][1]["day_header"] == "14/05/2026"
    assert "google.com/maps" in day["stops"][0]["google_maps_url"]


def test_generate_kml_produces_valid_xml_with_placemarks_and_linestring():
    stops = [
        {"name": "Colosseum & Forum", "name_he": "קולוסיאום", "lat": 41.8902, "lng": 12.4922, "day_header": "10/06/2026", "start_time": "09:00", "end_time": "10:30", "notes": "Morning"},
        {"name": "Trevi Fountain", "name_he": "מזרקת טרווי", "lat": 41.9009, "lng": 12.4833, "day_header": "10/06/2026", "start_time": "11:00", "end_time": "11:30", "notes": "Midday"},
    ]
    xml_str = generate_kml("Rome <Day 1>", stops)
    root = ET.fromstring(xml_str)
    ns = {"kml": "http://www.opengis.net/kml/2.2"}
    placemarks = root.findall(".//kml:Placemark", ns)
    assert len(placemarks) == 3  # 2 stops + 1 LineString
    line = root.find(".//kml:LineString/kml:coordinates", ns)
    assert line is not None
    assert "12.492200,41.890200,0" in (line.text or "")


def test_extract_endpoint_streams_sse_stages_and_fallback_result():
    client = _make_client()
    resp = client.post(
        "/api/v1/reel-to-itinerary/extract",
        json={
            "url": "https://www.tiktok.com/@travel/video/12345",
            "caption_hint": "Top spots in Paris for one day",
            "trip_date": "2026-07-04",
            "currency": "ILS",
            "locale": "he",
            "stream": True,
        },
        headers={"Accept": "text/event-stream"},
    )
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers["content-type"]
    body = resp.text
    assert "[STAGE: REEL_EXTRACT]" in body
    assert "[STAGE: GEOCODE_PLACES]" in body
    assert "[STAGE: ROUTE_OPTIMIZE]" in body

    result_lines = [line[5:].strip() for line in body.splitlines() if line.startswith("data:") and '"source_url"' in line]
    assert len(result_lines) == 1
    parsed = ReelExtractResponse.model_validate(json.loads(result_lines[0]))
    assert parsed.detected_city == "Paris"
    assert parsed.platform == "tiktok"
    assert parsed.fallback_used is True
    assert parsed.days[0].date_formatted == "04/07/2026"


def test_export_kml_endpoint_and_empty_rejection():
    client = _make_client()
    extract_resp = client.post(
        "/api/v1/reel-to-itinerary/extract",
        json={"url": "https://youtube.com/shorts/abc99", "caption_hint": "Tokyo ramen & Shibuya", "currency": "USD"},
    )
    assert extract_resp.status_code == 200
    data = extract_resp.json()
    assert data["detected_city"] == "Tokyo"
    assert data["currency"] == "USD"

    kml_resp = client.post(
        "/api/v1/reel-to-itinerary/export-kml",
        json={"title": data["title"], "city": data["detected_city"], "days": data["days"]},
    )
    assert kml_resp.status_code == 200
    assert "application/vnd.google-earth.kml+xml" in kml_resp.headers["content-type"]
    assert "<LineString>" in kml_resp.text

    bad_resp = client.post("/api/v1/reel-to-itinerary/export-kml", json={"title": "Empty", "days": [], "stops": []})
    assert bad_resp.status_code == 400


@pytest.mark.parametrize("city_hint", ["Rome secret spot"])
def test_offline_fallback_when_nominatim_returns_none(monkeypatch, city_hint):
    import asyncio

    async def fake_gemini(_text):
        return [
            {"id": "g1", "name": "Unknown Spot", "name_he": "אתר לא מוכר", "city": "Rome", "category": "sight", "duration_minutes": 45, "estimated_cost_usd": 10},
        ]

    async def fake_geocode(_name, _city):
        return None

    monkeypatch.setattr("app.tools.reel_itinerary_tools._extract_pois_with_gemini", fake_gemini)
    monkeypatch.setattr("app.tools.reel_itinerary_tools.geocode_place", fake_geocode)

    result = asyncio.run(extract_itinerary_from_reel({"url": "https://www.instagram.com/reel/XYZ/", "caption_hint": city_hint}))
    parsed = ReelExtractResponse.model_validate(result)
    assert parsed.fallback_used is True
    assert parsed.total_stops == 1
    assert parsed.warnings
