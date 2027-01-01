"""Offline pytest suite for Hotel 3D Sun, Noise & Walkability Twin (Agent #48)."""

from __future__ import annotations

import ast
import asyncio
import importlib.util
import json
import sys
import types
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.hotel_twin_routes import router as hotel_twin_router  # noqa: E402
from app.api.hotel_twin_schemas import AcousticRing, HotelTwinRequest, HotelTwinSceneJSON, SceneAnchorPin  # noqa: E402
from app.services.hotel_twin_service import create_hotel_twin, format_hotel_twin_sse_event  # noqa: E402
from app.tools.hotel_twin_tools import (  # noqa: E402
    analyze_hotel_3d_twin, compute_slope_percent, compute_solar_keyframes,
    sanitize_scene_ascii_label, score_noise_and_risk,
)


def _load_hotel_twin_handler():
    """Load hotel_twin_handler directly without triggering app.bot.__init__ (sqlalchemy)."""
    fake_bot = types.ModuleType("app.bot")
    fake_bot.__path__ = [str(BACKEND_DIR / "app" / "bot")]
    fake_tc = types.ModuleType("app.bot.telegram_client")
    fake_tc.TelegramBotClient = object
    with patch.dict(sys.modules, {"app.bot": fake_bot, "app.bot.telegram_client": fake_tc}):
        spec = importlib.util.spec_from_file_location("hotel_twin_handler", BACKEND_DIR / "app" / "bot" / "hotel_twin_handler.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod


def _sample_scene(**overrides) -> dict:
    base = {
        "schema_version": "1.0", "hotel_label": "Hotel Eden", "city_label": "Rome",
        "check_in_date": "15/07/2027", "lat": 41.906, "lon": 12.487,
        "quietness_score": 82, "noise_risk_level": "QUIET", "walkability_score": 90,
        "max_slope_percent": 3.5, "estimated_direct_sun_hours": 8.5,
        "solar_keyframes": [{"hour": 8, "azimuth_deg": 90.0, "elevation_deg": 25.0}, {"hour": 12, "azimuth_deg": 180.0, "elevation_deg": 68.0}],
        "acoustic_rings": [{"label": "Courtyard", "radius_m": 55.0, "risk_level": "QUIET"}],
        "anchors": [{"category": "metro", "label": "Metro Station", "offset_x_m": -80.0, "offset_y_m": 60.0, "elevation_gain_m": 4}],
    }
    base.update(overrides)
    return base


def test_request_schema_valid_and_invalid_dates():
    assert HotelTwinRequest(hotel_name="Hotel Eden", city="Rome", check_in_date="15/07/2027").render_mode == "auto_gpu"
    for bad in ("2027-07-15", "32/13/2027"):
        with pytest.raises(ValidationError):
            HotelTwinRequest(hotel_name="Hotel Eden", city="Rome", check_in_date=bad)
    with pytest.raises(ValidationError):
        HotelTwinRequest(hotel_name="Hotel Eden", city="Rome", check_in_date="15/07/2027", lat=99.0)


@pytest.mark.parametrize("bad", ["Hotel; rm -rf /", "__import__('os').system('id')", "Hotel `whoami`", "Hotel\nimport bpy", "eval(input())", "מלון עדן"])
def test_zero_rce_scene_json_rejects_unsafe_inputs(bad: str):
    with pytest.raises(ValidationError):
        HotelTwinSceneJSON(**_sample_scene(hotel_label=bad))
    with pytest.raises(ValidationError):
        AcousticRing(label=bad, radius_m=50.0, risk_level="QUIET")
    with pytest.raises(ValidationError):
        SceneAnchorPin(category="metro", label=bad, offset_x_m=10.0, offset_y_m=10.0, elevation_gain_m=0)


def test_zero_rce_scene_json_forbids_extra_fields():
    with pytest.raises(ValidationError):
        HotelTwinSceneJSON(**_sample_scene(python_script="print(1)"))
    assert HotelTwinSceneJSON(**_sample_scene()).total_frames == 144
    assert sanitize_scene_ascii_label("Hotel; `evil` Eden!") == "Hotel evil Eden"


def test_solar_noise_and_slope_math():
    summer_kf, summer_hrs = compute_solar_keyframes(41.9, "21/06/2027")
    winter_kf, winter_hrs = compute_solar_keyframes(41.9, "21/12/2027")
    assert len(summer_kf) == 12 and summer_hrs > winter_hrs
    assert max(k.elevation_deg for k in summer_kf) > max(k.elevation_deg for k in winter_kf)
    assert score_noise_and_risk(0, 0, 0)[1] == "QUIET"
    assert score_noise_and_risk(3, 1, 1)[1] == "MODERATE"
    assert score_noise_and_risk(5, 3, 2)[1] == "HIGH_NIGHTLIFE"
    assert compute_slope_percent(200, 16) == 8.0
    assert compute_slope_percent(0, 10) == 0.0


def test_offline_deterministic_fallback_and_webgl_status():
    req = HotelTwinRequest(hotel_name="Lisbon Hill Suites", city="Lisbon", check_in_date="10/08/2027")
    a1 = asyncio.run(analyze_hotel_3d_twin(req, live_network=False))
    a2 = asyncio.run(analyze_hotel_3d_twin(req, live_network=False))
    assert a1.fallback_used is True and a1.render_status == "webgl_fallback"
    assert a1.quietness_score == a2.quietness_score and a1.max_slope_percent > 0.0 and a1.scene_json is not None
    with patch("app.services.hotel_twin_service.probe_worker_online", new=AsyncMock(return_value=False)), \
         patch("app.services.hotel_twin_service.render_cpu_mp4", return_value=b"\x00\x00\x00\x18ftypmp42fake"):
        async def _cpu():
            r = await create_hotel_twin(req, live_network=False)
            for _ in range(50):
                j = await __import__("app.services.hotel_twin_service", fromlist=["get_hotel_twin_job"]).get_hotel_twin_job(r.job_id)
                if j.render_status == "completed":
                    return r, j
                await asyncio.sleep(0.05)
            return r, j
        res, job = asyncio.run(_cpu())
    assert res.render_engine == "cpu_fallback" and res.fallback_used is True and res.job_id
    assert job.render_status == "completed" and job.video_url and job.render_engine == "cpu_fallback"


def test_worker_online_dispatches_queued_job():
    req = HotelTwinRequest(hotel_name="Hotel Eden", city="Rome", check_in_date="15/07/2027", render_mode="auto_gpu")
    fake_resp = MagicMock()
    fake_resp.raise_for_status.return_value = None
    fake_resp.json.return_value = {"job_id": "gpu123", "status": "queued", "progress_pct": 0}
    fake_client = AsyncMock()
    fake_client.__aenter__.return_value.post.return_value = fake_resp
    with (
        patch("app.services.hotel_twin_service.resolve_worker_config", return_value=("https://gpu.example", "sec")),
        patch("app.services.hotel_twin_service.probe_worker_online", new=AsyncMock(return_value=True)),
        patch("app.services.hotel_twin_service.httpx.AsyncClient", return_value=fake_client),
    ):
        res = asyncio.run(create_hotel_twin(req, live_network=False))
    assert res.render_status == "queued" and res.job_id is not None


def test_blender_script_and_worker_zero_rce_invariants():
    script_src = (BACKEND_DIR / "scripts" / "blender" / "render_hotel_twin.py").read_text(encoding="utf-8")
    assert 'encoding="utf-8-sig"' in script_src and 'media_type = "VIDEO"' in script_src
    for forbidden in ("exec(", "eval(", "subprocess", "os.system", "__import__"):
        assert forbidden not in script_src
    ast.parse(script_src)
    worker_src = (BACKEND_DIR / "scripts" / "blender" / "local_worker.py").read_text(encoding="utf-8")
    for marker in ('"/render-hotel-twin"', "async with _render_sem:", "BELOW_NORMAL_PRIORITY_CLASS", "HOTEL_TWIN_TIMEOUT_SEC = 180", "(os.cpu_count() or 8) // 2"):
        assert marker in worker_src
    ast.parse(worker_src)


def test_fastapi_routes_and_sse_contract():
    app = FastAPI()
    app.include_router(hotel_twin_router, prefix="/api")
    client = TestClient(app)
    payload = {"hotel_name": "Hotel Eden", "city": "Rome", "check_in_date": "15/07/2027", "render_mode": "webgl_only"}
    with patch("app.tools.hotel_twin_tools._fetch_overpass_counts", new=AsyncMock(return_value=None)):
        r = client.post("/api/v1/hotels/3d-twin", json=payload)
        assert r.status_code == 200 and r.json()["render_status"] == "webgl_fallback" and r.json()["fallback_used"] is True
        sse = client.post("/api/v1/hotels/3d-twin?stream=true", json=payload)
        assert sse.status_code == 200 and "HOTEL_3D_TWIN" in sse.text
    assert client.get("/api/v1/hotels/3d-twin/missing-id").status_code == 404
    assert '"stage": "HOTEL_3D_TWIN"' in format_hotel_twin_sse_event(50, "rendering")


def test_mcp_tool_and_agents_registry():
    tree = ast.parse((BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8"))
    tools = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(isinstance(d, ast.Call) and ast.unparse(d.func) == "mcp.tool" for d in n.decorator_list)]
    assert len(tools) == 38 and "generate_hotel_3d_neighborhood_twin" in tools
    agents = json.loads((REPO_ROOT / ".agents" / "agents.json").read_text(encoding="utf-8"))["agents"]
    assert len(agents) == 52 and any(a["name"] == "hotel-3d-twin-specialist" for a in agents)


def test_telegram_hoteltwin_command():
    mod = _load_hotel_twin_handler()
    req = mod.parse_hoteltwin_args("Hotel Eden, Rome 15/07/2027")
    assert req.hotel_name == "Hotel Eden" and req.city == "Rome" and req.check_in_date == "15/07/2027"
    sent: list[tuple[str, str]] = []

    videos: list[bytes] = []

    class FakeClient:
        async def send_message(self, chat_id: str, text: str) -> dict:
            sent.append((chat_id, text))
            return {"ok": True}

        async def send_video(self, chat_id: str, data: bytes, **kw) -> dict:
            videos.append(data)
            return {"ok": True}

    with patch("app.services.hotel_twin_service.probe_worker_online", new=AsyncMock(return_value=False)), \
         patch("app.services.hotel_twin_service.render_cpu_mp4", return_value=b"\x00\x00\x00\x18ftypmp42fake"):
        res = asyncio.run(mod.handle_hoteltwin_command(FakeClient(), "12345", "Hotel Eden, Rome 15/07/2027", live_network=False))
    assert res["status"] == "ok" and res["render_status"] == "completed" and res["video_sent"] is True
    assert res["render_engine"] == "cpu_fallback" and len(videos) == 1
    assert len(sent) == 2 and "יוצר תאום 3D" in sent[0][1]  # immediate ack, then report
    assert "Hotel Eden" in sent[1][1] and "15/07/2027" in sent[1][1]


def test_cpu_render_produces_real_mp4():
    import shutil
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    from app.api.hotel_twin_schemas import HotelTwinSceneJSON
    from app.services.hotel_twin_cpu_render import FPS, FRAMES, HEIGHT, WIDTH, render_cpu_mp4
    assert (WIDTH, HEIGHT) == (1280, 720) and FRAMES / FPS == 6  # 720p, 6 seconds
    data = render_cpu_mp4(HotelTwinSceneJSON(**_sample_scene()))
    assert len(data) > 100_000 and b"ftyp" in data[:16]


def test_cpu_job_cache_single_flight():
    """Same hotel+date reuses one render (site + Telegram share the job)."""
    from unittest.mock import MagicMock
    from app.api.hotel_twin_schemas import HotelTwinRequest
    from app.services import hotel_twin_service as svc

    async def _run():
        req = HotelTwinRequest(hotel_name="Cache Hotel", city="Rome",
                               check_in_date="01/08/2027", render_mode="auto_gpu")
        render = MagicMock(return_value=b"\x00\x00\x00\x18ftypmp42fake")
        with patch.object(svc, "render_cpu_mp4", render), \
             patch.object(svc, "probe_worker_online", new=AsyncMock(return_value=False)):
            a1 = await svc.create_hotel_twin(req, live_network=False)
            a2 = await svc.create_hotel_twin(req, live_network=False)
            assert a1.job_id and a1.job_id == a2.job_id  # single-flight
            for _ in range(50):
                job = await svc.get_hotel_twin_job(a1.job_id)
                if job and job.render_status == "completed":
                    break
                await asyncio.sleep(0.05)
            assert job.render_status == "completed" and job.progress_pct == 100
            a3 = await svc.create_hotel_twin(req, live_network=False)
            assert a3.job_id == a1.job_id and a3.render_status == "completed"  # cache hit
        assert render.call_count == 1

    asyncio.run(_run())
