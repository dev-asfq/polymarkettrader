"""
Trading Intelligence Bot - Main Entry Point
Railway-ready Telegram bot for trading signals, insider tracking, wallet analysis & arbitrage
"""

import asyncio
import logging
import os
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from telegram import Update

from handlers.start import start_handler, help_handler
from handlers.signals import signals_handler, get_signals_handler
from handlers.insider import insider_handler, get_insider_handler
from handlers.wallets import (
    wallets_handler, add_wallet_handler, remove_wallet_handler,
    track_wallets_handler, wallet_input_handler
)
from handlers.arbitrage import arb_handler, get_arb_handler
from handlers.alerts import alerts_handler, toggle_alert_handler
from services.scheduler import start_scheduler

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Exception while handling update:", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        await update.effective_message.reply_text(
            "⚠️ An error occurred. Please try again later."
        )


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable not set!")

    app = Application.builder().token(token).build()

    # Core commands
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("help", help_handler))

    # Trading signals
    app.add_handler(CommandHandler("signals", signals_handler))
    app.add_handler(CommandHandler("getsignals", get_signals_handler))

    # Insider trades
    app.add_handler(CommandHandler("insider", insider_handler))
    app.add_handler(CommandHandler("getinsider", get_insider_handler))

    # Wallet tracking
    app.add_handler(CommandHandler("wallets", wallets_handler))
    app.add_handler(CommandHandler("addwallet", add_wallet_handler))
    app.add_handler(CommandHandler("removewallet", remove_wallet_handler))
    app.add_handler(CommandHandler("trackwallets", track_wallets_handler))

    # Arbitrage
    app.add_handler(CommandHandler("arb", arb_handler))
    app.add_handler(CommandHandler("getarb", get_arb_handler))

    # Alerts
    app.add_handler(CommandHandler("alerts", alerts_handler))

    # Callback query handlers (inline buttons)
    app.add_handler(CallbackQueryHandler(toggle_alert_handler, pattern="^alert_"))
    app.add_handler(CallbackQueryHandler(get_signals_handler, pattern="^signals_"))
    app.add_handler(CallbackQueryHandler(get_insider_handler, pattern="^insider_"))
    app.add_handler(CallbackQueryHandler(get_arb_handler, pattern="^arb_"))
    app.add_handler(CallbackQueryHandler(track_wallets_handler, pattern="^wallets_"))

    # Wallet address input
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        wallet_input_handler
    ))

    # Error handler
    app.add_error_handler(error_handler)

    # Start background scheduler
    start_scheduler(app)

    logger.info("🚀 Trading Bot starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
