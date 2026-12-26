"""
Standalone Async Long-Polling Telegram Bot Worker (`python -m app.bot.polling_runner`).
Concurrently polls Telegram `getUpdates` and runs a 6-hour (21600s) scheduled
deals broadcast loop with graceful shutdown on SIGINT/SIGTERM.
"""
import asyncio
import logging
import signal
from typing import Optional

from app.bot.telegram_service import telegram_bot_service
from app.db.database import init_db

logger = logging.getLogger("telegram_polling_runner")
BROADCAST_INTERVAL_SECONDS = 21600  # 6 hours


async def poll_updates_loop(stop_event: asyncio.Event, timeout: int = 25) -> None:
    """Continuously long-poll Telegram updates and dispatch to telegram_bot_service."""
    offset: Optional[int] = None
    warned_unconfigured = False

    while not stop_event.is_set():
        if not telegram_bot_service.client.is_configured:
            if not warned_unconfigured:
                logger.warning("TELEGRAM_BOT_TOKEN not configured; polling runner idling in simulation mode.")
                warned_unconfigured = True
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=30.0)
            except asyncio.TimeoutError:
                continue
            break

        warned_unconfigured = False
        try:
            updates = await telegram_bot_service.client.get_updates(offset=offset, timeout=timeout)
            for upd in updates:
                upd_id = upd.get("update_id")
                if isinstance(upd_id, int):
                    offset = max(offset or 0, upd_id + 1)
                try:
                    await telegram_bot_service.handle_update(upd)
                except Exception as exc:
                    logger.exception("Failed handling Telegram update %s: %s", upd_id, exc)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.error("Polling error: %s", exc)
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                continue


async def scheduled_deals_loop(
    stop_event: asyncio.Event,
    interval_seconds: int = BROADCAST_INTERVAL_SECONDS,
) -> None:
    """Broadcast hot vacation deals to subscribed users every 6 hours."""
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=float(interval_seconds))
            break
        except asyncio.TimeoutError:
            try:
                summary = await telegram_bot_service.broadcast_deals(limit=3)
                logger.info("Scheduled deals broadcast completed: %s", summary)
            except Exception as exc:
                logger.exception("Scheduled deals broadcast failed: %s", exc)
        except asyncio.CancelledError:
            break


async def run_bot_worker(
    stop_event: Optional[asyncio.Event] = None,
    poll_timeout: int = 25,
    broadcast_interval: int = BROADCAST_INTERVAL_SECONDS,
) -> None:
    """Initialize DB and run long polling + scheduled deals broadcast concurrently."""
    init_db()
    event = stop_event or asyncio.Event()
    loop = asyncio.get_running_loop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, event.set)
        except (NotImplementedError, RuntimeError):
            pass

    logger.info("Starting Wanderlust Telegram Bot worker (broadcast interval=%ss).", broadcast_interval)
    await asyncio.gather(
        poll_updates_loop(event, timeout=poll_timeout),
        scheduled_deals_loop(event, interval_seconds=broadcast_interval),
    )
    logger.info("Wanderlust Telegram Bot worker shut down cleanly.")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    # Prevent httpx/httpcore from logging full request URLs containing bot tokens or API keys.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    try:
        asyncio.run(run_bot_worker())
    except KeyboardInterrupt:
        logger.info("Telegram bot worker interrupted; exiting.")


if __name__ == "__main__":
    main()
