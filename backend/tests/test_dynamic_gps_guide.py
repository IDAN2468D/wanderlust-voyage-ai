"""Deterministic offline test suite for Dynamic Global GPS Audio Tour Guide (/guide V2).

100% mocked HTTP/LLM/TTS via httpx.MockTransport — zero live network calls in CI.
Covers:
1. Curated priority (<= 250m, source="curated", zero HTTP calls).
2. wikipedia_he dynamic hit (User-Agent, <= 80 words, html.escape, live badge).
3. wikipedia_en fallback (empty he -> en, Hebrew narration <= 80 words + tip).
4. nominatim fallback (empty he & en -> OSM Hebrew neighborhood/street narration).
5. Graceful miss & zero coordinate leakage (Null Island, Timeout, HTTP 500, caplog).
6. 30-min RAM cooldown for dynamic POIs (skip / other chat / expired at t+1800).
7. allow_dynamic=False backwards compatibility (250m message, 0 HTTP calls).
8. Static AST privacy audit (gps_dynamic_lookup.py & gps_guide_tool.py).
9. Wiring contract checks (service, routes, MCP tool #22) & <= 200 LOC cap.
10. Host allow-list SSRF protection in _safe_get_json.
"""
from __future__ import annotations

import ast
import asyncio
import logging
import pathlib
import sys
from typing import Any

import httpx
import pytest
from pydantic import ValidationError

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.tools.swarm_v2 import gps_dynamic_lookup, gps_guide_tool
from app.tools.swarm_v2.schemas import GuideLocationRequest, GuidePoiMatch

RISHON_LAT, RISHON_LON = 31.973123, 34.792456
DIZENGOFF_LAT, DIZENGOFF_LON = 32.0780, 34.7742
FAR_LAT, FAR_LON = 35.123456, 136.654321


@pytest.fixture(autouse=True)
def _clean_cooldown() -> None:
    gps_guide_tool.reset_cooldown_cache()
    yield
    gps_guide_tool.reset_cooldown_cache()


def _fake_voice_ok(script_he: str, lang_code: str = "he-IL") -> dict[str, Any]:
    return {"audio_bytes": b"OggS\x00fake", "ready": True, "len": 9}


def _make_client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def _wiki_geo_response(title: str, pageid: int = 12345, dist: float = 420.5) -> httpx.Response:
    return httpx.Response(200, json={"query": {"geosearch": [{"pageid": pageid, "title": title, "dist": dist}]}})


def _wiki_empty_response() -> httpx.Response:
    return httpx.Response(200, json={"query": {"geosearch": []}})


# ---------------------------------------------------------------------------
# 1. Curated priority (0 HTTP calls)
# ---------------------------------------------------------------------------

def test_curated_priority_dizengoff_zero_http(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gps_guide_tool, "synthesize_guide_voice", _fake_voice_ok)
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        raise AssertionError("HTTP must NOT be called for curated hits")

    async def run():
        async with _make_client(handler) as client:
            return await gps_guide_tool.match_nearby_poi_async(
                chat_id=101, lat=DIZENGOFF_LAT, lon=DIZENGOFF_LON, now_ts=1000.0, client=client
            )

    res = asyncio.run(run())
    assert calls == []
    assert res.matched is True
    assert res.cooldown_skipped is False
    assert res.poi is not None
    assert res.poi.source == "curated"
    assert res.poi.distance_m <= 250.0
    assert "זוהה בזמן אמת" not in res.caption_html
    assert "המיקום מעובד בזיכרון בלבד" in res.caption_html


# ---------------------------------------------------------------------------
# 2. wikipedia_he dynamic hit + User-Agent + <=80 words + HTML escaping + badge
# ---------------------------------------------------------------------------

def test_dynamic_wikipedia_he_hit_escape_user_agent_and_badge(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gps_guide_tool, "synthesize_guide_voice", _fake_voice_ok)
    seen_headers: list[str] = []
    seen_hosts: list[str] = []
    long_extract = " ".join(
        [f"מילה{i}" for i in range(110)]
    ) + " (הערה בסוגריים) <script>alert(1)</script> & אתר"

    def handler(request: httpx.Request) -> httpx.Response:
        seen_hosts.append(request.url.host)
        seen_headers.append(request.headers.get("user-agent", ""))
        if request.url.host == "he.wikipedia.org" and "/w/api.php" in request.url.path:
            return _wiki_geo_response("בית יד לבנים <script>&x", pageid=77701, dist=312.4)
        if request.url.host == "he.wikipedia.org" and "/page/summary/" in request.url.path:
            return httpx.Response(200, json={
                "title": "בית יד לבנים <script>&x",
                "pageid": 77701,
                "description": "מוזיאון & אתר בראשון לציון",
                "extract": long_extract,
            })
        raise AssertionError(f"Unexpected request: {request.url}")

    async def run():
        async with _make_client(handler) as client:
            return await gps_guide_tool.match_nearby_poi_async(
                chat_id=202, lat=RISHON_LAT, lon=RISHON_LON, now_ts=2000.0, client=client
            )

    res = asyncio.run(run())
    assert seen_hosts == ["he.wikipedia.org", "he.wikipedia.org"]
    assert all(ua == gps_dynamic_lookup.USER_AGENT for ua in seen_headers)
    assert res.matched is True
    assert res.cooldown_skipped is False
    assert res.poi is not None
    assert res.poi.source == "wikipedia_he"
    assert res.poi.poi_id == "dyn_wiki_he_77701"
    assert res.poi.distance_m <= 1000.0
    assert 0 < res.word_count <= 80
    assert len(res.script_he.split()) <= 80
    assert res.voice_ready is True
    # XSS escaping & live-discovery badge
    assert "<script>" not in res.caption_html
    assert "&lt;script&gt;" in res.caption_html
    assert "&amp;" in res.caption_html
    assert "זוהה בזמן אמת" in res.caption_html
    assert "ויקיפדיה עברית" in res.caption_html


# ---------------------------------------------------------------------------
# 3. wikipedia_en fallback
# ---------------------------------------------------------------------------

def test_dynamic_wikipedia_en_fallback(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gps_guide_tool, "synthesize_guide_voice", _fake_voice_ok)
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        if request.url.host == "he.wikipedia.org":
            return _wiki_empty_response()
        if request.url.host == "en.wikipedia.org" and "/w/api.php" in request.url.path:
            return _wiki_geo_response("Nagoya Science Museum", pageid=88802, dist=540.0)
        if request.url.host == "en.wikipedia.org" and "/page/summary/" in request.url.path:
            return httpx.Response(200, json={
                "title": "Nagoya Science Museum",
                "pageid": 88802,
                "description": "Science museum in Nagoya, Japan",
                "extract": "Home to one of the largest planetariums in the world.",
            })
        raise AssertionError(f"Unexpected request: {request.url}")

    async def run():
        async with _make_client(handler) as client:
            return await gps_guide_tool.match_nearby_poi_async(
                chat_id=303, lat=FAR_LAT, lon=FAR_LON, now_ts=3000.0, client=client
            )

    res = asyncio.run(run())
    assert calls == ["he.wikipedia.org", "en.wikipedia.org", "en.wikipedia.org"]
    assert res.matched is True
    assert res.poi is not None
    assert res.poi.source == "wikipedia_en"
    assert res.poi.city == "Nagoya"
    assert res.poi.tip
    assert 0 < res.word_count <= 80
    assert len(res.script_he.split()) <= 80
    # Hebrew narration check
    assert any("\u0590" <= ch <= "\u05ff" for ch in res.script_he)
    assert "ויקיפדיה אנגלית" in res.caption_html
    assert "זוהה בזמן אמת" in res.caption_html


# ---------------------------------------------------------------------------
# 4. nominatim fallback
# ---------------------------------------------------------------------------

def test_dynamic_nominatim_fallback(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gps_guide_tool, "synthesize_guide_voice", _fake_voice_ok)
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        if request.url.host in ("he.wikipedia.org", "en.wikipedia.org"):
            return _wiki_empty_response()
        if request.url.host == "nominatim.openstreetmap.org":
            assert request.headers.get("user-agent") == gps_dynamic_lookup.USER_AGENT
            return httpx.Response(200, json={
                "osm_type": "way",
                "osm_id": 990011,
                "name": "רוטשילד",
                "display_name": "רוטשילד, ראשון לציון, ישראל",
                "address": {"road": "רוטשילד", "suburb": "מרכז העיר", "city": "ראשון לציון"},
            })
        raise AssertionError(f"Unexpected request: {request.url}")

    async def run():
        async with _make_client(handler) as client:
            return await gps_guide_tool.match_nearby_poi_async(
                chat_id=404, lat=RISHON_LAT, lon=RISHON_LON, now_ts=4000.0, client=client
            )

    res = asyncio.run(run())
    assert calls == ["he.wikipedia.org", "en.wikipedia.org", "nominatim.openstreetmap.org"]
    assert res.matched is True
    assert res.poi is not None
    assert res.poi.source == "nominatim"
    assert res.poi.poi_id == "dyn_osm_way_990011"
    assert res.poi.city == "ראשון לציון"
    assert res.poi.distance_m <= 1000.0
    assert res.poi.tip
    assert 0 < res.word_count <= 80
    assert any("\u0590" <= ch <= "\u05ff" for ch in res.script_he)
    assert "OpenStreetMap" in res.caption_html
    assert "זוהה בזמן אמת" in res.caption_html


# ---------------------------------------------------------------------------
# 5. Graceful miss & zero coordinate leakage (Null Island, Timeout, HTTP 500)
# ---------------------------------------------------------------------------

def test_null_island_short_circuits_zero_http(caplog: pytest.LogCaptureFixture):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        raise AssertionError("Null Island must short-circuit with 0 HTTP calls")

    with caplog.at_level(logging.DEBUG):
        async def run():
            async with _make_client(handler) as client:
                return await gps_guide_tool.match_nearby_poi_async(
                    chat_id=505, lat=0.0, lon=0.0, now_ts=5000.0, client=client
                )

        res = asyncio.run(run())

    assert calls == []
    assert res.matched is False
    assert res.poi is None
    assert "1,000" in res.caption_html
    assert "0.0" not in res.caption_html


@pytest.mark.parametrize("mode", ["timeout", "http_500"])
def test_graceful_miss_and_zero_coord_leakage(mode: str, caplog: pytest.LogCaptureFixture):
    lat, lon = 31.973987, 34.792654
    prev_httpx_lvl = logging.getLogger("httpx").level
    prev_httpcore_lvl = logging.getLogger("httpcore").level
    # Mirror app.main production logging guard so httpx INFO URLs don't leak GPS query params.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    def handler(request: httpx.Request) -> httpx.Response:
        if mode == "timeout":
            raise httpx.TimeoutException("timed out", request=request)
        return httpx.Response(500, text=f"server err {lat} {lon}")

    try:
        with caplog.at_level(logging.DEBUG):
            async def run():
                async with _make_client(handler) as client:
                    return await gps_guide_tool.match_nearby_poi_async(
                        chat_id=506, lat=lat, lon=lon, now_ts=5000.0, client=client
                    )

            res = asyncio.run(run())
    finally:
        logging.getLogger("httpx").setLevel(prev_httpx_lvl)
        logging.getLogger("httpcore").setLevel(prev_httpcore_lvl)

    assert res.matched is False
    assert res.poi is None
    for secret in (str(lat), str(lon), "31.9739", "34.7926"):
        assert secret not in caplog.text
        assert secret not in res.caption_html


def test_main_suppresses_httpx_info_url_logging():
    main_src = (BACKEND_DIR / "app" / "main.py").read_text(encoding="utf-8")
    assert 'logging.getLogger("httpx").setLevel(logging.WARNING)' in main_src
    assert 'logging.getLogger("httpcore").setLevel(logging.WARNING)' in main_src


# ---------------------------------------------------------------------------
# 6. 30-min RAM cooldown for dynamic POIs
# ---------------------------------------------------------------------------

def test_dynamic_cooldown_skip_other_chat_and_expiry(monkeypatch: pytest.MonkeyPatch):
    narration_calls: list[str] = []
    tts_calls: list[str] = []
    summary_calls: list[str] = []

    orig_narration = gps_dynamic_lookup.build_hebrew_narration

    async def spy_narration(*args, **kwargs):
        narration_calls.append(args[0])
        return await orig_narration(*args, **kwargs)

    def spy_tts(script_he: str, lang_code: str = "he-IL") -> dict[str, Any]:
        tts_calls.append(script_he)
        return _fake_voice_ok(script_he, lang_code)

    monkeypatch.setattr(gps_guide_tool, "build_hebrew_narration", spy_narration)
    monkeypatch.setattr(gps_guide_tool, "synthesize_guide_voice", spy_tts)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "he.wikipedia.org" and "/w/api.php" in request.url.path:
            return _wiki_geo_response("גן העיר ראשון לציון", pageid=60606, dist=290.0)
        if request.url.host == "he.wikipedia.org" and "/page/summary/" in request.url.path:
            summary_calls.append(request.url.path)
            return httpx.Response(200, json={
                "title": "גן העיר ראשון לציון",
                "pageid": 60606,
                "description": "פארק בראשון לציון",
                "extract": "גן ציבורי ותיק בלב העיר ראשון לציון.",
            })
        raise AssertionError(f"Unexpected request: {request.url}")

    async def run():
        async with _make_client(handler) as client:
            r1 = await gps_guide_tool.match_nearby_poi_async(601, RISHON_LAT, RISHON_LON, now_ts=10_000.0, client=client)
            r2 = await gps_guide_tool.match_nearby_poi_async(601, RISHON_LAT, RISHON_LON, now_ts=10_500.0, client=client)
            r3 = await gps_guide_tool.match_nearby_poi_async(602, RISHON_LAT, RISHON_LON, now_ts=10_500.0, client=client)
            r4 = await gps_guide_tool.match_nearby_poi_async(601, RISHON_LAT, RISHON_LON, now_ts=11_800.0, client=client)
            return r1, r2, r3, r4

    r1, r2, r3, r4 = asyncio.run(run())
    assert r1.matched is True and r1.cooldown_skipped is False
    assert r2.matched is True and r2.cooldown_skipped is True
    assert r3.matched is True and r3.cooldown_skipped is False
    assert r4.matched is True and r4.cooldown_skipped is False
    # Narration & TTS MUST execute exactly 3 times (r1, r3, r4) — skipped for r2
    assert len(narration_calls) == 3
    assert len(tts_calls) == 3
    # Sanity: summary_calls ran during discovery (4 calls unless cached by discovery)
    assert len(summary_calls) >= 3


# ---------------------------------------------------------------------------
# 7. allow_dynamic=False backwards compatibility + schema bounds
# ---------------------------------------------------------------------------

def test_allow_dynamic_false_backwards_compat():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        raise AssertionError("HTTP must NOT be called when allow_dynamic=False")

    async def run():
        async with _make_client(handler) as client:
            return await gps_guide_tool.match_nearby_poi_async(
                chat_id=707, lat=RISHON_LAT, lon=RISHON_LON, allow_dynamic=False, now_ts=7000.0, client=client
            )

    res = asyncio.run(run())
    assert calls == []
    assert res.matched is False
    assert "250 מטר" in res.caption_html

    # Schema contract assertions
    req = GuideLocationRequest(chat_id=1, lat=RISHON_LAT, lon=RISHON_LON)
    assert req.allow_dynamic is True
    m = GuidePoiMatch(poi_id="p1", name="Test", city="C", distance_m=1000.0, source="nominatim")
    assert m.source == "nominatim" and m.distance_m == 1000.0
    with pytest.raises(ValidationError):
        GuidePoiMatch(poi_id="p1", name="Test", city="C", distance_m=1000.1, source="nominatim")


# ---------------------------------------------------------------------------
# 8. Static AST privacy audit (both gps_dynamic_lookup.py & gps_guide_tool.py)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("filename", ["gps_dynamic_lookup.py", "gps_guide_tool.py"])
def test_static_ast_privacy_audit(filename: str):
    path = BACKEND_DIR / "app" / "tools" / "swarm_v2" / filename
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports: set[str] = set()
    forbidden_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
        elif isinstance(node, ast.Name) and node.id in ("print", "logging", "logger"):
            forbidden_names.add(node.id)
    forbidden_modules = ("sqlalchemy", "swarm_v2_store", "logging", "app.db")
    assert not any(f in imp for imp in imports for f in forbidden_modules), f"Forbidden import in {filename}: {imports}"
    assert not forbidden_names, f"Forbidden logging/print name in {filename}: {forbidden_names}"


# ---------------------------------------------------------------------------
# 9. Wiring contract checks & <= 200 LOC cap
# ---------------------------------------------------------------------------

def test_wiring_contracts_and_loc_caps():
    loc_targets = [
        BACKEND_DIR / "app" / "tools" / "swarm_v2" / "schemas.py",
        BACKEND_DIR / "app" / "tools" / "swarm_v2" / "gps_dynamic_lookup.py",
        BACKEND_DIR / "app" / "tools" / "swarm_v2" / "gps_guide_tool.py",
        BACKEND_DIR / "app" / "services" / "swarm_v2" / "swarm_v2_service.py",
        BACKEND_DIR / "app" / "api" / "swarm_v2_routes.py",
    ]
    for p in loc_targets:
        loc = len(p.read_text(encoding="utf-8").splitlines())
        assert loc <= 200, f"{p.name} exceeds 200 LOC ({loc})"

    def _has_await_match_with_allow_dynamic(path: pathlib.Path, fn_name: str) -> bool:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.AsyncFunctionDef) and node.name == fn_name:
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Await) and isinstance(sub.value, ast.Call):
                        callee = sub.value.func
                        name = callee.id if isinstance(callee, ast.Name) else callee.attr if isinstance(callee, ast.Attribute) else ""
                        if name == "match_nearby_poi_async":
                            kw_names = {kw.arg for kw in sub.value.keywords}
                            if "allow_dynamic" in kw_names:
                                return True
        return False

    svc_path = BACKEND_DIR / "app" / "services" / "swarm_v2" / "swarm_v2_service.py"
    routes_path = BACKEND_DIR / "app" / "api" / "swarm_v2_routes.py"
    mcp_path = BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py"

    assert _has_await_match_with_allow_dynamic(svc_path, "handle_guide_location")
    assert _has_await_match_with_allow_dynamic(routes_path, "gps_audio_guide_endpoint")
    assert _has_await_match_with_allow_dynamic(mcp_path, "trigger_gps_audio_guide")


# ---------------------------------------------------------------------------
# 10. Host allow-list SSRF protection
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "bad_url",
    [
        "http://he.wikipedia.org/w/api.php",
        "https://evil.example.com/w/api.php",
        "https://169.254.169.254/latest/meta-data/",
        "https://en.wikipedia.org.evil.com/api/rest_v1/page/summary/x",
        "ftp://nominatim.openstreetmap.org/reverse",
    ],
)
def test_ssrf_safe_get_json_rejects_disallowed_urls(bad_url: str):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        raise AssertionError(f"SSRF guard failed for {bad_url}")

    async def run():
        async with _make_client(handler) as client:
            return await gps_dynamic_lookup._safe_get_json(client, bad_url)

    assert asyncio.run(run()) is None
    assert calls == []
