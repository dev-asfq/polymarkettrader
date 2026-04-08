"""Trading signals handlers."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.signals import get_trading_signals, get_funding_signal_summary
from utils.formatting import fmt_usd, fmt_pct, score_emoji, direction_emoji, chain_emoji, divider
from utils.database import get_user


async def signals_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show signals menu."""
    keyboard = [
        [
            InlineKeyboardButton("🔥 High Score (80+)", callback_data="signals_high"),
            InlineKeyboardButton("✅ All (65+)", callback_data="signals_all"),
        ],
        [
            InlineKeyboardButton("📈 Long Only", callback_data="signals_long"),
            InlineKeyboardButton("📉 Short Only", callback_data="signals_short"),
        ],
        [
            InlineKeyboardButton("💸 Funding Rates", callback_data="signals_funding"),
        ],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "📊 *Trading Signals*\nSelect signal type:",
        parse_mode="Markdown",
        reply_markup=markup
    )


async def get_signals_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Fetch and display trading signals."""
    query = update.callback_query
    is_callback = query is not None

    if is_callback:
        await query.answer()
        data = query.data
        send = query.edit_message_text
    else:
        data = "signals_all"
        send = update.message.reply_text

    # Loading message
    loading_msg = None
    if not is_callback:
        loading_msg = await update.message.reply_text("⏳ Fetching signals...")
    else:
        await query.edit_message_text("⏳ Fetching signals...")

    # Funding rates
    if data == "signals_funding":
        rates = await get_funding_signal_summary()
        if not rates:
            await send("❌ Could not fetch funding rates.", parse_mode="Markdown")
            return

        lines = [f"💸 *FUNDING RATE SIGNALS*\n{divider()}"]
        for r in rates[:8]:
            signal_em = "🔴" if r["signal"] == "SHORT" else "🟢"
            lines.append(
                f"\n{signal_em} *{r['symbol']}* → {r['signal']}\n"
                f"  Funding: `{r['funding_pct']:.4f}%`\n"
                f"  Logic: _{'Longs overlevered → short' if r['signal'] == 'SHORT' else 'Shorts overlevered → long'}_"
            )
        lines.append(f"\n{divider()}\n_Updated just now_")
        await send("\n".join(lines), parse_mode="Markdown")
        return

    # Regular signals
    min_score = 80 if data == "signals_high" else 65
    direction_filter = None
    if data == "signals_long":
        direction_filter = "LONG"
        min_score = 65
    elif data == "signals_short":
        direction_filter = "SHORT"
        min_score = 65

    signals = await get_trading_signals(min_score=min_score)

    if direction_filter:
        signals = [s for s in signals if s["direction"] == direction_filter]

    if not signals:
        await send("📭 No signals meeting criteria right now. Try `/getsignals` later.", parse_mode="Markdown")
        return

    lines = [f"📊 *TRADING SIGNALS* ({len(signals)} found)\n{divider()}"]

    for s in signals[:8]:
        em = score_emoji(s["score"])
        de = direction_emoji(s["direction"])
        ce = chain_emoji(s.get("chain", ""))
        funding_str = f"\n  Funding: `{s['funding']:.4f}%`" if s.get("funding") is not None else ""
        vol_ratio_str = f"  Vol Spike: `{s['volume_ratio']:.1f}x`\n" if s.get("volume_ratio") else ""

        lines.append(
            f"\n{em} *{s['symbol']}* {de} `{s['direction']}`  {ce}\n"
            f"  Score: `{s['score']}/100`  Price: `{fmt_usd(s['price'])}`\n"
            f"  24h: `{fmt_pct(s['change_24h'])}`  Vol: `{fmt_usd(s['volume_24h'])}`\n"
            f"{vol_ratio_str}"
            f"  Source: _{s['source']}_{funding_str}"
        )

    lines.append(f"\n{divider()}\n⚠️ _Not financial advice. DYOR._")

    keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data="signals_all")]]
    markup = InlineKeyboardMarkup(keyboard)

    try:
        await send("\n".join(lines), parse_mode="Markdown", reply_markup=markup)
    except Exception:
        await send("\n".join(lines), parse_mode="Markdown")
