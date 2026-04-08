"""Alert management handlers."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from utils.database import get_user, update_user


def _alerts_keyboard(user: dict) -> InlineKeyboardMarkup:
    def toggle_label(key: str, label: str) -> str:
        return f"{'✅' if user.get(key, True) else '❌'} {label}"

    keyboard = [
        [InlineKeyboardButton(
            toggle_label("alerts_enabled", "Master Alerts"),
            callback_data="alert_master"
        )],
        [
            InlineKeyboardButton(
                toggle_label("signal_alerts", "📊 Signals"),
                callback_data="alert_signals"
            ),
            InlineKeyboardButton(
                toggle_label("insider_alerts", "🕵️ Insider"),
                callback_data="alert_insider"
            ),
        ],
        [
            InlineKeyboardButton(
                toggle_label("arb_alerts", "⚡ Arbitrage"),
                callback_data="alert_arb"
            ),
            InlineKeyboardButton(
                toggle_label("wallet_alerts", "👛 Wallets"),
                callback_data="alert_wallets"
            ),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def alerts_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Display alert settings."""
    user_id = update.effective_user.id
    user = get_user(user_id)

    master = user.get("alerts_enabled", True)
    msg = (
        "🔔 *Alert Settings*\n"
        "─────────────────────\n"
        f"Master: {'✅ ON' if master else '❌ OFF'}\n\n"
        "Toggle individual alert types below.\n"
        "_Alerts auto-send on schedule:_\n"
        "• Signals: every 30 min\n"
        "• Arb: every 15 min\n"
        "• Insider: every 2 hours"
    )
    await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=_alerts_keyboard(user))


async def toggle_alert_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Toggle an alert setting via callback."""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    user = get_user(user_id)
    action = query.data

    key_map = {
        "alert_master": "alerts_enabled",
        "alert_signals": "signal_alerts",
        "alert_insider": "insider_alerts",
        "alert_arb": "arb_alerts",
        "alert_wallets": "wallet_alerts",
    }

    key = key_map.get(action)
    if key:
        current = user.get(key, True)
        update_user(user_id, {key: not current})
        user = get_user(user_id)

    master = user.get("alerts_enabled", True)
    msg = (
        "🔔 *Alert Settings*\n"
        "─────────────────────\n"
        f"Master: {'✅ ON' if master else '❌ OFF'}\n\n"
        "Toggle individual alert types below.\n"
        "_Alerts auto-send on schedule:_\n"
        "• Signals: every 30 min\n"
        "• Arb: every 15 min\n"
        "• Insider: every 2 hours"
    )
    await query.edit_message_text(msg, parse_mode="Markdown", reply_markup=_alerts_keyboard(user))
