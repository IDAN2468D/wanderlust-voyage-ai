"""Verification suite for Blender 3D City Tour Video (Agent #40)."""

from __future__ import annotations

import ast
import asyncio
import importlib.util
import os
import subprocess
import sys
import types
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from pydantic import ValidationError

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.blender_tour_routes import router as tour_router
from app.api.blender_tour_schemas import TourVideoPlan, TourVideoRequest
from app.services import blender_profiles, blender_tour_service, osm_city_cache
from app.tools.blender_tour_tools import build_tour_video_plan, sanitize_3d_label


def _load_file(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_bot_tour_modules() -> tuple[Any, Any]:
    """Import TelegramBotClient and tour_video_handler without requiring sqlalchemy."""
    try:
        from app.bot import telegram_client, tour_video_handler

        return telegram_client, tour_video_handler
    except ModuleNotFoundError:
        pkg = types.ModuleType("app.bot")
        pkg.__path__ = [str(BACKEND_DIR / "app" / "bot")]
        sys.modules.setdefault("app.bot", pkg)
        tc = _load_file("app.bot.telegram_client", BACKEND_DIR / "app" / "bot" / "telegram_client.py")
        th = _load_file("app.bot.tour_video_handler", BACKEND_DIR / "app" / "bot" / "tour_video_handler.py")
        return tc, th


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(tour_router, prefix="/api")
    return TestClient(app)


def test_plan_validation_and_sanitize_zero_rce() -> None:
    clean = sanitize_3d_label("Paris'; __import__('os').system('calc')\n\"<script>")
    assert all(ch not in clean for ch in ("'", ";", "\n", "<"))
    with pytest.raises(ValidationError):
        TourVideoRequest(stops=[])

    p1 = build_tour_video_plan(["Paris - Eiffel Tower", "Rome - Colosseum"], profile="preview")
    p2 = build_tour_video_plan(["Paris - Eiffel Tower", "Rome - Colosseum"], profile="preview")
    assert isinstance(p1, TourVideoPlan) and len(p1.plan_hash) == 64
    assert p1.plan_hash == p2.plan_hash and p1.plan_id != p2.plan_id
    assert p1.profile_config["width"] == 1280 and p1.total_frames == p1.fps * p1.duration_sec


def test_sha256_cache_hit_skips_blender(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(blender_tour_service, "TOUR_VIDEOS_DIR", tmp_path)
    monkeypatch.setattr(blender_tour_service, "_jobs", {})
    req = TourVideoRequest(stops=["Paris - Eiffel Tower"], profile="preview")
    plan = build_tour_video_plan(req.stops, req.profile, req.title, req.trip_id, req.lighting)
    data = b"\x00\x00\x00\x18ftypmp42cached"
    (tmp_path / f"tour_{plan.plan_hash[:20]}.mp4").write_bytes(data)
    monkeypatch.setattr(blender_tour_service, "get_capabilities", lambda: pytest.fail("cache miss"))
    res = asyncio.run(blender_tour_service.submit_tour_video_job(req))
    assert res.status == "completed" and res.cached is True and res.progress_pct == 100 and res.file_size_bytes == len(data)


def test_osm_overpass_fallback_on_timeout_and_429(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(osm_city_cache, "CITY_CACHE_DIR", tmp_path)
    async def _timeout(self: Any, *a: Any, **kw: Any) -> Any: raise httpx.ReadTimeout("timeout")
    monkeypatch.setattr(httpx.AsyncClient, "post", _timeout)
    g1 = asyncio.run(osm_city_cache.fetch_city_geometry("Paris", "Eiffel Tower", 48.858, 2.294))
    assert g1 and len(g1) <= 600 and g1[0]["source"] == "procedural"
    async def _http_429(self: Any, *a: Any, **kw: Any) -> httpx.Response: return httpx.Response(429, text="limited")
    monkeypatch.setattr(httpx.AsyncClient, "post", _http_429)
    assert g1 == asyncio.run(osm_city_cache.fetch_city_geometry("Paris", "Eiffel Tower", 48.858, 2.294, force_refresh=True))


def test_semaphore_serializes_concurrent_renders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(blender_tour_service, "TOUR_VIDEOS_DIR", tmp_path)
    monkeypatch.setattr(blender_tour_service, "_render_sem", asyncio.Semaphore(1))
    monkeypatch.setattr(blender_tour_service, "_jobs", {})
    active = peak = 0
    class _FakeStdout:
        def __aiter__(self) -> Any:
            async def _gen() -> Any:
                yield b"Fra:10 Mem:100M\n"
                await asyncio.sleep(0.03)
                yield b"Video append frame 240\n"
            return _gen()
    class _FakeProc:
        def __init__(self, out_path: Path) -> None:
            self.pid, self.stdout, self._out = 9999, _FakeStdout(), out_path
        async def wait(self) -> int:
            nonlocal active
            self._out.write_bytes(b"mp4data")
            active -= 1
            return 0
    async def _fake_exec(*cmd: str, **kw: Any) -> _FakeProc:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.04)
        return _FakeProc(Path(cmd[cmd.index("--out") + 1]))
    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)
    plan = build_tour_video_plan(["Paris - Eiffel Tower"], profile="preview")
    async def _run_both() -> None:
        for jid in ("j1", "j2"):
            blender_tour_service._jobs[jid] = {"job_id": jid, "status": "queued", "progress_pct": 0}
        await asyncio.gather(
            blender_tour_service._run_local_blender("j1", plan, {}, tmp_path / "j1.mp4", "blender"),
            blender_tour_service._run_local_blender("j2", plan, {}, tmp_path / "j2.mp4", "blender"),
        )
    asyncio.run(_run_both())
    assert peak == 1 and blender_tour_service._jobs["j1"]["status"] == "completed" and blender_tour_service._jobs["j2"]["status"] == "completed"


def test_progress_parser_and_windows_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    assert blender_tour_service.parse_blender_progress("Fra:120 Mem:412M", 240) == 50
    assert blender_tour_service.parse_blender_progress("Video append frame 180", 240) == 75
    assert blender_tour_service.parse_blender_progress("Saved session recovery", 240) is None
    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    assert blender_profiles.get_cpu_thread_cap() == 8
    monkeypatch.setattr(sys, "platform", "win32")
    expected_flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0x4000) | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    assert blender_profiles.get_windows_creation_flags() == expected_flags
    monkeypatch.setattr(sys, "platform", "linux")
    assert blender_profiles.get_windows_creation_flags() == 0


def test_local_worker_secret_auth_and_plan_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    lw = _load_file("local_worker", BACKEND_DIR / "scripts" / "blender" / "local_worker.py")
    monkeypatch.setattr(lw, "WORKER_SECRET", "top-secret-token")
    client = TestClient(lw.app)
    assert client.get("/jobs/missing").status_code == 401
    assert client.get("/jobs/missing", headers={"X-Worker-Secret": "wrong"}).status_code == 401
    assert client.get("/jobs/missing", headers={"X-Worker-Secret": "top-secret-token"}).status_code == 404
    assert lw._plan_hash({"plan_hash": "a" * 64, "plan_id": "x"}) == "a" * 20
    assert lw._plan_hash({"plan_id": "1", "a": 1}) == lw._plan_hash({"plan_id": "2", "a": 1})
    assert ".." not in lw._plan_hash({"plan_hash": "../escape", "a": 1})


def test_offline_capabilities_post_503_and_streaming_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BLENDER_BIN_PATH", "")
    monkeypatch.setenv("BLENDER_WORKER_URL", "")
    monkeypatch.setattr(blender_tour_service, "_jobs", {})
    client = _make_client()
    caps = client.get("/api/v1/tour-videos/capabilities")
    assert caps.status_code == 200 and caps.json()["available"] is False and caps.json()["reason"] == "worker_offline"
    post = client.post("/api/v1/tour-videos", json={"stops": ["Paris - Eiffel Tower"]})
    assert post.status_code == 503 and post.json()["reason"] == "worker_offline"

    payload = b"ftypmp42" * 2048
    mp4 = tmp_path / "tour_demo.mp4"
    mp4.write_bytes(payload)
    blender_tour_service._jobs["ok1"] = {"job_id": "ok1", "status": "completed", "mode": "local", "file": str(mp4)}
    assert isinstance(asyncio.run(blender_tour_service.stream_tour_video_response("ok1")), StreamingResponse)
    dl = client.get("/api/v1/tour-videos/ok1/file")
    assert dl.status_code == 200 and dl.headers["content-type"].startswith("video/mp4") and dl.content == payload


def test_mcp_tool_and_telegram_tourvideo_registration(monkeypatch: pytest.MonkeyPatch) -> None:
    tree = ast.parse((BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8"))
    tools = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and any("tool" in ast.unparse(d) for d in n.decorator_list)]
    assert "generate_blender_city_tour_video" in tools
    tg_src = (BACKEND_DIR / "app" / "bot" / "telegram_service.py").read_text(encoding="utf-8")
    assert 'cmd == "/tourvideo"' in tg_src and "handle_tourvideo_command" in tg_src

    tc, th = _load_bot_tour_modules()
    assert th.parse_tourvideo_args("cinematic Paris, Rome") == ("cinematic", ["Paris", "Rome"])
    monkeypatch.setenv("BLENDER_BIN_PATH", "")
    monkeypatch.setenv("BLENDER_WORKER_URL", "")
    client = tc.TelegramBotClient(token="")
    result = asyncio.run(th.handle_tourvideo_command(client, "12345", "preview Paris"))
    assert result["status"] == "offline" and client.simulated_messages and "אינו זמין" in client.simulated_messages[0]["text"]


def test_render_engine_switching_eevee_and_ultra_cycles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def _mk_scene() -> Any:
        return types.SimpleNamespace(
            render=types.SimpleNamespace(image_settings=types.SimpleNamespace(media_type=""), ffmpeg=types.SimpleNamespace()),
            eevee=types.SimpleNamespace(taa_render_samples=0),
            cycles=types.SimpleNamespace(),
        )

    dev_optix, dev_cpu = types.SimpleNamespace(type="OPTIX", use=False), types.SimpleNamespace(type="CPU", use=True)
    prefs = types.SimpleNamespace(devices=[dev_optix, dev_cpu], get_devices=lambda: None, compute_device_type="")
    fake_bpy = types.SimpleNamespace(
        context=types.SimpleNamespace(scene=_mk_scene(), preferences=types.SimpleNamespace(addons={"cycles": types.SimpleNamespace(preferences=prefs)}))
    )
    fake_geo = types.SimpleNamespace(build_city_cluster=None, build_flight_arc=None, make_material=None)
    monkeypatch.setitem(sys.modules, "bpy", fake_bpy)
    monkeypatch.setitem(sys.modules, "mathutils", types.SimpleNamespace(Vector=tuple))
    monkeypatch.setitem(sys.modules, "city_geometry_builder", fake_geo)
    rct = _load_file("render_city_tour_test", BACKEND_DIR / "scripts" / "blender" / "render_city_tour.py")

    out = str(tmp_path / "tour.mp4")
    rct.configure_render({"duration_sec": 10, "profile_config": blender_profiles.get_profile_config("preview")}, out)
    assert fake_bpy.context.scene.render.engine == "BLENDER_EEVEE" and fake_bpy.context.scene.eevee.taa_render_samples == 16
    assert fake_bpy.context.scene.render.image_settings.media_type == "VIDEO"

    fake_bpy.context.scene = _mk_scene()
    rct.configure_render({"duration_sec": 10, "profile_config": blender_profiles.get_profile_config("ultra_cycles")}, out)
    sc = fake_bpy.context.scene
    assert sc.render.engine == "CYCLES" and sc.cycles.device == "GPU" and sc.cycles.denoiser == "OPTIX"
    assert sc.cycles.use_denoising is True and sc.cycles.adaptive_threshold == 0.05 and sc.render.use_persistent_data is True
    assert dev_optix.use is True and dev_cpu.use is False

    fake_bpy.context.scene = _mk_scene()
    fake_bpy.context.preferences.addons = {}
    rct.configure_render({"duration_sec": 10, "profile_config": blender_profiles.get_profile_config("ultra_cycles")}, out)
    assert fake_bpy.context.scene.cycles.device == "CPU" and fake_bpy.context.scene.cycles.denoiser == "OPENIMAGEDENOISE"

