"""setWebhook-on-startup: URL resolution, secret pass-through, safe skips."""
import asyncio

from app.bot import webhook_setup
from app.bot.telegram_client import TelegramBotClient


def _run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


def test_resolve_from_render_external_url(monkeypatch):
    monkeypatch.delenv("TELEGRAM_WEBHOOK_URL", raising=False)
    monkeypatch.setattr(webhook_setup.settings, "TELEGRAM_WEBHOOK_URL", "")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://wanderlust-voyage-ai.onrender.com/")
    assert webhook_setup.resolve_webhook_url() == (
        "https://wanderlust-voyage-ai.onrender.com/api/telegram/webhook"
    )


def test_resolve_full_url_kept_and_override_wins(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://other.onrender.com")
    monkeypatch.setenv(
        "TELEGRAM_WEBHOOK_URL", "https://example.com/api/telegram/webhook"
    )
    assert webhook_setup.resolve_webhook_url() == "https://example.com/api/telegram/webhook"


def test_resolve_rejects_http_and_missing(monkeypatch):
    monkeypatch.delenv("TELEGRAM_WEBHOOK_URL", raising=False)
    monkeypatch.setattr(webhook_setup.settings, "TELEGRAM_WEBHOOK_URL", "")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "http://localhost:8000")
    assert webhook_setup.resolve_webhook_url() is None
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    assert webhook_setup.resolve_webhook_url() is None


def test_ensure_skips_without_token(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://x.onrender.com")
    result = _run(webhook_setup.ensure_telegram_webhook(TelegramBotClient(token="")))
    assert result == {"ok": False, "skipped": True, "reason": "token_not_configured"}


def test_ensure_calls_set_webhook_with_secret(monkeypatch):
    monkeypatch.delenv("TELEGRAM_WEBHOOK_URL", raising=False)
    monkeypatch.setattr(webhook_setup.settings, "TELEGRAM_WEBHOOK_URL", "")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://wanderlust-voyage-ai.onrender.com")
    monkeypatch.setattr(webhook_setup.settings, "TELEGRAM_WEBHOOK_SECRET", "s3cret-value")
    calls = {}

    class FakeClient:
        is_configured = True

        async def set_webhook(self, url, secret_token=None):
            calls["url"] = url
            calls["secret_token"] = secret_token
            return {"ok": True, "mode": "live", "result": True}

    result = _run(webhook_setup.ensure_telegram_webhook(FakeClient()))
    assert result["ok"] is True
    assert calls == {
        "url": "https://wanderlust-voyage-ai.onrender.com/api/telegram/webhook",
        "secret_token": "s3cret-value",
    }


def test_ensure_never_raises_on_api_failure(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://x.onrender.com")
    monkeypatch.delenv("TELEGRAM_WEBHOOK_URL", raising=False)
    monkeypatch.setattr(webhook_setup.settings, "TELEGRAM_WEBHOOK_URL", "")

    class BoomClient:
        is_configured = True

        async def set_webhook(self, url, secret_token=None):
            raise RuntimeError("network down")

    result = _run(webhook_setup.ensure_telegram_webhook(BoomClient()))
    assert result["ok"] is False and result["skipped"] is False
