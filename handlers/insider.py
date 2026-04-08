"""Insider/whale activity handlers."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.insider import get_all_insider_data
from utils.formatting import fmt_usd, fmt_pct, fmt_addr, divider


async def insider_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show insider menu."""
    keyboard = [
        [
            InlineKeyboardButton("🐳 Whale Transfers", callback_data="insider_whales"),
            InlineKeyboardButton("📉 TVL Changes", callback_data="insider_tvl"),
        ],
        [
            InlineKeyboardButton("💎 Smart Money Yields", callback_data="insider_smart"),
            InlineKeyboardButton("📊 All Insider Data", callback_data="insider_all"),
        ],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🕵️ *Insider & Whale Tracker*\nSelect data type:",
        parse_mode="Markdown",
        reply_markup=markup
    )


async def get_insider_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Fetch and display insider data."""
    query = update.callback_query
    is_callback = query is not None

    if is_callback:
        await query.answer()
        data = query.data
        send = query.edit_message_text
    else:
        data = "insider_all"
        send = update.message.reply_text

    await (query.edit_message_text("⏳ Scanning on-chain activity...") if is_callback
           else update.message.reply_text("⏳ Scanning on-chain activity..."))

    insider_data = await get_all_insider_data()

    if data == "insider_whales":
        transfers = insider_data.get("whale_transfers", [])
        if not transfers:
            await send("No large whale transfers found right now.", parse_mode="Markdown")
            return

        lines = [f"🐳 *WHALE TRANSFERS*\n{divider()}"]
        for t in transfers[:6]:
            lines.append(
                f"\n💰 `{fmt_usd(t['value_usd'])}`\n"
                f"  From: _{t['from_label']}_ `{fmt_addr(t['from'])}`\n"
                f"  To: _{t['to_label']}_ `{fmt_addr(t['to'])}`\n"
                f"  Amount: `{t['value_eth']:.2f} ETH`\n"
                f"  Time: `{t['timestamp'][:16]}`"
            )
        lines.append(f"\n{divider()}\n_Live Ethereum mainnet data_")
        await send("\n".join(lines), parse_mode="Markdown")

    elif data == "insider_tvl":
        changes = insider_data.get("tvl_changes", [])
        if not changes:
            await send("No significant TVL changes detected.", parse_mode="Markdown")
            return

        lines = [f"📉 *PROTOCOL TVL CHANGES*\n{divider()}"]
        for c in changes[:8]:
            em = "🔴" if c["action"] == "BEARISH" else "🟢"
            lines.append(
                f"\n{em} *{c['protocol']}* ({c['chain']})\n"
                f"  TVL: `{fmt_usd(c['tvl'])}`\n"
                f"  24h: `{fmt_pct(c['change_1d'])}`  7d: `{fmt_pct(c.get('change_7d', 0))}`\n"
                f"  Signal: _{c['signal']}_"
            )
        await send("\n".join(lines), parse_mode="Markdown")

    elif data == "insider_smart":
        smart = insider_data.get("smart_money", [])
        if not smart:
            await send("No smart money signals found.", parse_mode="Markdown")
            return

        lines = [f"💎 *SMART MONEY SIGNALS*\n{divider()}"]
        for s in smart[:6]:
            conf_bar = "█" * (s.get("confidence", 0) // 10) + "░" * (10 - s.get("confidence", 0) // 10)
            lines.append(
                f"\n✅ *{s['protocol']}* — {s['pool']}\n"
                f"  Chain: `{s['chain']}`\n"
                f"  APY: `{s['apy']:.1f}%`  TVL: `{fmt_usd(s['tvl'])}`\n"
                f"  APY Change: `{fmt_pct(s.get('apy_change', 0))}`\n"
                f"  Confidence: `{conf_bar}` {s.get('confidence', 0)}%"
            )
        await send("\n".join(lines), parse_mode="Markdown")

    else:  # All data
        lines = [f"🕵️ *INSIDER INTELLIGENCE REPORT*\n{divider()}"]

        # Top TVL changes
        changes = insider_data.get("tvl_changes", [])[:3]
        if changes:
            lines.append("\n*📊 Protocol TVL Signals:*")
            for c in changes:
                em = "🔴" if c["action"] == "BEARISH" else "🟢"
                lines.append(f"  {em} *{c['protocol']}* `{fmt_pct(c['change_1d'])}` 24h | TVL: `{fmt_usd(c['tvl'])}`")

        # Smart money
        smart = insider_data.get("smart_money", [])[:3]
        if smart:
            lines.append("\n*💎 Smart Money Yield Plays:*")
            for s in smart:
                lines.append(f"  ✅ *{s['protocol']}* — `{s['apy']:.1f}%` APY on {s['chain']}")

        # Whale transfers
        transfers = insider_data.get("whale_transfers", [])[:2]
        if transfers:
            lines.append("\n*🐳 Recent Whale Moves:*")
            for t in transfers:
                lines.append(f"  💰 `{fmt_usd(t['value_usd'])}` | {t['from_label']} → {t['to_label']}")

        lines.append(f"\n{divider()}\n_Data refreshed just now_")
        keyboard = [[InlineKeyboardButton("🔄 Refresh All", callback_data="insider_all")]]
        try:
            await send("\n".join(lines), parse_mode="Markdown",
                       reply_markup=InlineKeyboardMarkup(keyboard))
        except Exception:
            await send("\n".join(lines), parse_mode="Markdown")
