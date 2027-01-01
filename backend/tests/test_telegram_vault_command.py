"""Telegram /vault command (Agent #39) + /help coverage for new commands."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.bot.handlers.vault_handler import handle_vault_command, parse_vault_args
from app.bot.subscriber_store import HELP_TEXT_HE
from app.bot.telegram_client import TelegramBotClient


def test_parse_vault_args_destination_date_days():
    req = parse_vault_args("Rome 15/07/2027 5")
    assert req.destination == "Rome"
    assert req.start_date == "15/07/2027"
    assert req.duration_days == 5


def test_parse_vault_args_defaults():
    req = parse_vault_args("")
    assert req.destination == "Rome"
    assert req.duration_days == 5
    assert req.start_date


def test_parse_vault_args_rejects_bad_date():
    try:
        parse_vault_args("Rome 99/99/2027")
    except ValueError:
        return
    raise AssertionError("expected ValueError for invalid calendar date")


def test_handle_vault_command_sends_summary_and_html_document():
    client = TelegramBotClient(token="")
    result = asyncio.run(handle_vault_command(client, "12345", "Rome 15/07/2027 5"))
    assert result["status"] == "ok"
    assert result["action"] == "vault"
    assert result["document_sent"] is True
    assert result["document_bytes"] > 0
    texts = [m.get("text", "") for m in client.simulated_messages]
    assert any("כספת אופליין" in t for t in texts)
    docs = [m for m in client.simulated_messages if m.get("document")]
    assert len(docs) == 1
    assert docs[0]["filename"].endswith(".html")
    assert b"<html" in docs[0]["content"].lower() or b"<!doctype" in docs[0]["content"].lower()


def test_handle_vault_command_invalid_date():
    client = TelegramBotClient(token="")
    result = asyncio.run(handle_vault_command(client, "12345", "Rome 99/99/2027"))
    assert result["status"] == "invalid_args"


def test_help_text_lists_new_commands():
    for cmd in ("/vault", "/vat", "/jetlag", "/hoteltwin", "/autoswap", "/multicity", "/lens", "/voice"):
        assert cmd in HELP_TEXT_HE
