"""Arbitrage opportunity handlers."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.arbitrage import get_all_arb_opportunities
from utils.formatting import fmt_usd, fmt_pct, divider


async def arb_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show arbitrage menu."""
    keyboard = [
        [
            InlineKeyboardButton("⚡ All Arb", callback_data="arb_all"),
            InlineKeyboardButton("🎯 Polymarket", callback_data="arb_polymarket"),
        ],
        [
            InlineKeyboardButton("🔄 DEX/CEX", callback_data="arb_dex"),
            InlineKeyboardButton("💰 Funding Rate", callback_data="arb_funding"),
        ],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "⚡ *Arbitrage Scanner*\nSelect arb type:",
        parse_mode="Markdown",
        reply_markup=markup
    )


async def get_arb_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Fetch and display arbitrage opportunities."""
    query = update.callback_query
    is_callback = query is not None

    if is_callback:
        await query.answer()
        data = query.data
        send = query.edit_message_text
    else:
        data = "arb_all"
        send = update.message.reply_text

    await (query.edit_message_text("⏳ Scanning for arbitrage...") if is_callback
           else update.message.reply_text("⏳ Scanning for arbitrage..."))

    arb_data = await get_all_arb_opportunities()

    if data == "arb_polymarket":
        opps = arb_data.get("polymarket", [])
        if not opps:
            await send("📭 No Polymarket arb found right now.", parse_mode="Markdown")
            return

        lines = [f"🎯 *POLYMARKET ARBITRAGE*\n{divider()}"]
        for o in opps:
            profit_bar = "█" * min(10, int(o["profit_pct"] * 5))
            lines.append(
                f"\n💡 _{o['question'][:60]}..._\n"
                f"  YES: `{o['yes_price']:.3f}` | NO: `{o['no_price']:.3f}` | Sum: `{o['total']:.3f}`\n"
                f"  Profit: `{o['profit_pct']:.2f}%` {profit_bar}\n"
                f"  Strategy: _{o['strategy']}_\n"
                f"  Liquidity: `{fmt_usd(o['liquidity'])}`  Confidence: `{o['confidence']}%`"
            )
        lines.append(f"\n{divider()}\n⚠️ _Verify independently before trading_")
        await send("\n".join(lines), parse_mode="Markdown")

    elif data == "arb_dex":
        opps = arb_data.get("dex_cex", [])
        if not opps:
            await send("📭 No DEX/CEX arb detected.", parse_mode="Markdown")
            return

        lines = [f"🔄 *DEX / CEX ARBITRAGE*\n{divider()}"]
        for o in opps:
            if o.get("profit_pct", 0) <= 0:
                continue
            lines.append(
                f"\n*{o['token']}*\n"
                f"  CEX (Binance): `{fmt_usd(o['cex_price'])}`\n"
                f"  DEX ({o.get('dex', '?')}): `{fmt_usd(o['dex_price'])}`\n"
                f"  Spread: `{o['price_diff_pct']:.3f}%` | Net: `{o['profit_pct']:.3f}%`\n"
                f"  Strategy: _{o['strategy']}_\n"
                f"  DEX Liquidity: `{fmt_usd(o['dex_liquidity'])}`"
            )
        lines.append(f"\n{divider()}\n_Net profit after ~0.3% fees_")
        await send("\n".join(lines), parse_mode="Markdown")

    elif data == "arb_funding":
        opps = arb_data.get("funding_rate", [])
        if not opps:
            await send("📭 No funding rate arb right now.", parse_mode="Markdown")
            return

        lines = [f"💰 *FUNDING RATE ARBITRAGE*\n{divider()}"]
        for o in opps:
            lines.append(
                f"\n*{o['symbol']}*\n"
                f"  Funding Rate: `{o['funding_rate']:.4f}%`\n"
                f"  Annualized Yield: `{o['annualized_yield']:.1f}%`\n"
                f"  Basis: `{o['basis_pct']:.3f}%`\n"
                f"  Strategy: _{o['strategy']}_\n"
                f"  Risk Level: `{o['risk']}`  Confidence: `{o['confidence']}%`"
            )
        lines.append(f"\n{divider()}\n_Funding paid 3x daily on Binance_")
        await send("\n".join(lines), parse_mode="Markdown")

    else:  # All arb
        poly = arb_data.get("polymarket", [])[:2]
        dex = arb_data.get("dex_cex", [])[:3]
        funding = arb_data.get("funding_rate", [])[:3]
        total = arb_data.get("total_opportunities", 0)

        lines = [
            f"⚡ *ARBITRAGE DASHBOARD*\n"
            f"Found `{total}` opportunities\n{divider()}"
        ]

        if poly:
            lines.append("\n*🎯 Polymarket:*")
            for o in poly:
                lines.append(
                    f"  💡 _{o['question'][:45]}..._\n"
                    f"     Profit: `{o['profit_pct']:.2f}%` | {o['strategy']}"
                )

        if dex:
            lines.append("\n*🔄 DEX/CEX:*")
            for o in dex:
                if o.get("profit_pct", 0) > 0:
                    lines.append(
                        f"  {o['token']}: `{o['profit_pct']:.3f}%` net | _{o['strategy']}_"
                    )

        if funding:
            lines.append("\n*💰 Funding Rate:*")
            for o in funding:
                lines.append(
                    f"  {o['symbol']}: `{o['annualized_yield']:.1f}%` APY | _{o['strategy'][:40]}_"
                )

        lines.append(f"\n{divider()}\n⚠️ _Always verify before executing. DYOR._")
        keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data="arb_all")]]
        try:
            await send("\n".join(lines), parse_mode="Markdown",
                       reply_markup=InlineKeyboardMarkup(keyboard))
        except Exception:
            await send("\n".join(lines), parse_mode="Markdown")
