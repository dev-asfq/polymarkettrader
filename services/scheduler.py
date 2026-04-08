"""
Background scheduler for periodic alerts.
Sends trading signals, insider alerts, and arb opportunities to all users.
"""

import asyncio
import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from telegram.ext import Application
from telegram.error import TelegramError

from services.signals import get_trading_signals
from services.insider import get_all_insider_data
from services.arbitrage import get_all_arb_opportunities
from utils.database import get_all_users
from utils.formatting import fmt_usd, fmt_pct, score_emoji, direction_emoji, chain_emoji, divider

logger = logging.getLogger(__name__)
_scheduler: AsyncIOScheduler = None


async def send_signal_alerts(app: Application) -> None:
    """Broadcast top trading signals to all subscribed users."""
    try:
        signals = await get_trading_signals(min_score=78)
        if not signals:
            return

        top = signals[:3]
        lines = ["📊 *AUTO SIGNAL ALERT*\n" + divider()]
        for s in top:
            em = score_emoji(s["score"])
            de = direction_emoji(s["direction"])
            lines.append(
                f"\n{em} *{s['symbol']}* {de} {s['direction']}\n"
                f"  Score: `{s['score']}/100`\n"
                f"  Price: `{fmt_usd(s['price'])}`  24h: `{fmt_pct(s['change_24h'])}`\n"
                f"  Vol: `{fmt_usd(s['volume_24h'])}`  Source: _{s['source']}_"
            )

        message = "\n".join(lines)
        for user in get_all_users():
            if user.get("alerts_enabled") and user.get("signal_alerts"):
                try:
                    await app.bot.send_message(
                        chat_id=user["id"],
                        text=message,
                        parse_mode="Markdown"
                    )
                except TelegramError as e:
                    logger.warning(f"Failed to send to {user['id']}: {e}")
                await asyncio.sleep(0.05)  # Rate limit

    except Exception as e:
        logger.error(f"Signal alert error: {e}")


async def send_arb_alerts(app: Application) -> None:
    """Broadcast top arbitrage opportunities."""
    try:
        arb_data = await get_all_arb_opportunities()
        all_arbs = (
            arb_data.get("dex_cex", [])[:2] +
            arb_data.get("funding_rate", [])[:2]
        )
        all_arbs = [a for a in all_arbs if a.get("profit_pct", 0) > 0.3]

        if not all_arbs:
            return

        lines = ["⚡ *ARBITRAGE ALERT*\n" + divider()]
        for a in all_arbs[:3]:
            lines.append(
                f"\n*{a['type']}*\n"
                f"  Token: `{a.get('token', a.get('symbol', '?'))}`\n"
                f"  Profit: `{a.get('profit_pct', 0):.2f}%`\n"
                f"  Strategy: _{a.get('strategy', '?')}_"
            )

        message = "\n".join(lines)
        for user in get_all_users():
            if user.get("alerts_enabled") and user.get("arb_alerts"):
                try:
                    await app.bot.send_message(
                        chat_id=user["id"],
                        text=message,
                        parse_mode="Markdown"
                    )
                except TelegramError as e:
                    logger.warning(f"Failed to send arb to {user['id']}: {e}")
                await asyncio.sleep(0.05)

    except Exception as e:
        logger.error(f"Arb alert error: {e}")


async def send_insider_alerts(app: Application) -> None:
    """Broadcast major insider/whale activity."""
    try:
        data = await get_all_insider_data()
        tvl_changes = [c for c in data.get("tvl_changes", []) if abs(c.get("change_1d", 0)) > 20]

        if not tvl_changes:
            return

        lines = ["🕵️ *INSIDER ACTIVITY ALERT*\n" + divider()]
        for c in tvl_changes[:3]:
            emoji = "🔴" if c["action"] == "BEARISH" else "🟢"
            lines.append(
                f"\n{emoji} *{c['protocol']}* ({c['chain']})\n"
                f"  TVL: `{fmt_usd(c['tvl'])}`\n"
                f"  24h Change: `{fmt_pct(c['change_1d'])}`\n"
                f"  Signal: _{c['signal']}_"
            )

        message = "\n".join(lines)
        for user in get_all_users():
            if user.get("alerts_enabled") and user.get("insider_alerts"):
                try:
                    await app.bot.send_message(
                        chat_id=user["id"],
                        text=message,
                        parse_mode="Markdown"
                    )
                except TelegramError as e:
                    logger.warning(f"Failed to send insider to {user['id']}: {e}")
                await asyncio.sleep(0.05)

    except Exception as e:
        logger.error(f"Insider alert error: {e}")


def start_scheduler(app: Application) -> None:
    """Initialize and start the APScheduler."""
    global _scheduler

    async def job_signals():
        await send_signal_alerts(app)

    async def job_arb():
        await send_arb_alerts(app)

    async def job_insider():
        await send_insider_alerts(app)

    scheduler = AsyncIOScheduler()

    # Signals every 30 minutes
    scheduler.add_job(
        job_signals,
        IntervalTrigger(minutes=30),
        id="signal_alerts",
        replace_existing=True
    )

    # Arb every 15 minutes
    scheduler.add_job(
        job_arb,
        IntervalTrigger(minutes=15),
        id="arb_alerts",
        replace_existing=True
    )

    # Insider every 2 hours
    scheduler.add_job(
        job_insider,
        IntervalTrigger(hours=2),
        id="insider_alerts",
        replace_existing=True
    )

    scheduler.start()
    _scheduler = scheduler
    logger.info("✅ Scheduler started: signals(30m), arb(15m), insider(2h)")
