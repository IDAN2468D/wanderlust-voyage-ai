"""Offline tests for Agent #37: Live Voice Concierge & Spatial Audio Phrasebook."""

from __future__ import annotations

import asyncio
import base64
import json
import re
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.agents.orchestrator import stream_multi_agent_execution, voice_concierge_agent
from app.api.voice_schemas import MAX_VOICE_AUDIO_BYTES
from app.bot import live_translator_handler
from app.main import app
from app.mcp.travel_mcp_server import generate_travel_phrasebook
from app.tools.voice_concierge_tools import (
    answer_voice_query,
    build_phrasebook_response,
    format_speech_summary,
    get_phrasebook_cards,
    validate_ram_audio_bytes,
)

client = TestClient(app)


def test_tokyo_phrasebook_hebrew_phonetics_and_locale():
    resp = build_phrasebook_response(
        destination="Tokyo",
        categories=["taxi", "allergy_kosher"],
        language="he",
    )
    assert resp["lang_code"] == "ja"
    assert resp["tts_locale"] == "ja-JP"
    assert resp["fallback_used"] is True
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", resp["generated_at"])
    cats = {c["category"] for c in resp["cards"]}
    assert "taxi" in cats and "allergy_kosher" in cats
    assert any(any("\u3040" <= ch <= "\u9fff" for ch in c["local_text"]) for c in resp["cards"])
    assert all(c["hebrew_phonetic"] and c["tts_locale"] == "ja-JP" for c in resp["cards"])


def test_all_10_languages_and_spec_categories():
    expected_langs = ("he", "en", "ja", "it", "fr", "es", "el", "th", "de", "ar")
    spec_cats = ("taxi", "hotel", "allergy_kosher", "emergency", "shopping")
    for code in expected_langs:
        res = build_phrasebook_response(destination=code, categories=list(spec_cats), language="he")
        assert res["lang_code"] == code
        seen = {c["category"] for c in res["cards"]}
        assert set(spec_cats).issubset(seen)
        for card in res["cards"]:
            assert card["local_text"] and card["meaning_he"] and card["meaning_en"] and card["hebrew_phonetic"]
        if code in ("he", "ar"):
            assert all(c["rtl_local"] is True for c in res["cards"])


def test_live_translator_handler_bridge_compatibility():
    expected_langs = ("he", "en", "ja", "it", "fr", "es", "el", "th", "de", "ar")
    for code in expected_langs:
        for cat in ("allergy", "kosher", "taxi", "hotel", "medical", "emergency"):
            direct = get_phrasebook_cards(destination=code, category=cat)
            assert direct and direct[0]["local_text"] and direct[0]["meaning_he"] and direct[0]["hebrew_phonetic"]
            bridged = live_translator_handler._get_phrasebook_entries(code, cat)
            assert bridged and bridged[0][0] == direct[0]["local_text"]
            if code != "en":
                assert "Does this contain nuts" not in bridged[0][0]


def test_api_phrasebook_endpoint_and_validation():
    ok = client.post(
        "/api/v1/voice/phrasebook",
        json={"destination": "Rome", "categories": ["taxi", "shopping"], "language": "he"},
    )
    assert ok.status_code == 200
    data = ok.json()
    assert data["lang_code"] == "it" and data["tts_locale"] == "it-IT"
    assert data["fallback_used"] is True
    assert any("Tax-Free" in c["local_text"] for c in data["cards"] if c["category"] == "shopping")

    bad_cat = client.post(
        "/api/v1/voice/phrasebook",
        json={"destination": "Rome", "categories": ["invalid_cat"], "language": "he"},
    )
    assert bad_cat.status_code == 422

    empty_dest = client.post("/api/v1/voice/phrasebook", json={"destination": "   ", "categories": ["taxi"]})
    assert empty_dest.status_code == 422


def test_api_concierge_stream_sse_events_and_concise_reply():
    with client.stream(
        "POST",
        "/api/v1/voice/concierge-stream",
        json={
            "query": "מה מזג האוויר בטוקיו מחר ואיפה יש אוכל כשר קרוב?",
            "destination": "Tokyo",
            "language": "he",
            "currency": "ILS",
        },
    ) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers["content-type"]
        body = "".join(resp.iter_text())

    assert "[STAGE: VOICE_CONCIERGE]" in body
    assert "event: speech" in body
    assert "event: done" in body
    speech_line = next(line for line in body.splitlines() if line.startswith("data:") and '"spoken_text"' in line)
    speech_payload = json.loads(speech_line.split("data:", 1)[1].strip())
    assert speech_payload["fallback_used"] is True
    assert speech_payload["tts_locale"] == "he-IL"
    assert speech_payload["currency"] == "ILS"
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", speech_payload["date_formatted"])
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", speech_payload["spoken_text"].strip()) if s]
    assert len(sentences) <= 3


def test_offline_fallback_and_speech_summary_sanitizer():
    raw = "<b>First sentence.</b> Second sentence! https://example.com Third sentence? Fourth sentence. Fifth sentence."
    trimmed = format_speech_summary(raw, max_sentences=3)
    assert "<b>" not in trimmed and "https://" not in trimmed
    assert "Fourth" not in trimmed and "Fifth" not in trimmed

    reply = asyncio.run(
        answer_voice_query(query="How much is lunch in Paris?", destination="Paris", language="en", currency="EUR")
    )
    assert reply["fallback_used"] is True
    assert reply["tts_locale"] == "en-US"
    assert "€" in reply["spoken_text"]


def test_ram_only_audio_size_guard():
    small_b64 = base64.b64encode(b"OggS-test-audio").decode("ascii")
    assert validate_ram_audio_bytes(small_b64) == len(b"OggS-test-audio")

    oversized_b64 = base64.b64encode(b"x" * (MAX_VOICE_AUDIO_BYTES + 128)).decode("ascii")
    resp = client.post(
        "/api/v1/voice/concierge-stream",
        json={"query": "hello", "destination": "Tokyo", "audio_base64": oversized_b64},
    )
    assert resp.status_code == 413


def test_mcp_tool_generate_travel_phrasebook():
    raw_json = generate_travel_phrasebook(destination="Athens", categories=["taxi", "emergency"], language="he")
    parsed = json.loads(raw_json)
    assert parsed["lang_code"] == "el"
    assert parsed["tts_locale"] == "el-GR"
    assert len(parsed["cards"]) >= 2


def test_orchestrator_hook_and_stage_telemetry():
    hook_res = voice_concierge_agent(destination="Bangkok", categories=["allergy_kosher"])
    assert hook_res["lang_code"] == "th" and hook_res["tts_locale"] == "th-TH"

    future_start = (date.today() + timedelta(days=30)).isoformat()

    async def _collect() -> str:
        chunks = []
        async for evt in stream_multi_agent_execution(
            origin="TLV",
            destination="Tokyo",
            start_date=future_start,
            duration_days=4,
            total_budget=2500.0,
            interests=["culture", "food"],
        ):
            chunks.append(evt)
        return "".join(chunks)

    stream_text = asyncio.run(_collect())
    assert "[STAGE: VOICE_CONCIERGE]" in stream_text
    assert "generate_travel_phrasebook" in stream_text
