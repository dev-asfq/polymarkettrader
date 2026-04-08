"""Wallet tracking handlers."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.wallets import analyze_wallet, track_multiple_wallets
from utils.database import (
    get_user, get_wallets, add_wallet, remove_wallet,
    set_waiting_for_wallet, is_waiting_for_wallet
)
from utils.formatting import fmt_usd, fmt_pct, fmt_addr, divider


async def wallets_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show wallet dashboard."""
    user_id = update.effective_user.id
    wallets = get_wallets(user_id)

    keyboard = [
        [
            InlineKeyboardButton("➕ Add Wallet", callback_data="wallets_add"),
            InlineKeyboardButton("📊 Analyze All", callback_data="wallets_analyze"),
        ],
    ]

    if wallets:
        for i, w in enumerate(wallets):
            keyboard.append([
                InlineKeyboardButton(f"🔍 {fmt_addr(w)}", callback_data=f"wallets_single_{i}"),
                InlineKeyboardButton("🗑️", callback_data=f"wallets_remove_{i}"),
            ])

    markup = InlineKeyboardMarkup(keyboard)
    count = len(wallets)
    msg = (
        f"👛 *Wallet Tracker*\n{divider()}\n"
        f"Tracked: `{count}/10` wallets\n\n"
    )
    if wallets:
        for i, w in enumerate(wallets, 1):
            msg += f"`{i}.` `{w}`\n"
    else:
        msg += "_No wallets tracked. Add up to 10 addresses._"

    await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=markup)


async def add_wallet_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Prompt user to enter wallet address."""
    user_id = update.effective_user.id
    set_waiting_for_wallet(user_id, True)
    await update.message.reply_text(
        "👛 *Add Wallet*\n\nSend me the wallet address to track:\n"
        "• ETH: `0x...` (42 chars)\n"
        "• Solana: base58 address (32-44 chars)\n\n"
        "_Send /cancel to cancel_",
        parse_mode="Markdown"
    )


async def remove_wallet_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Remove wallet by address argument."""
    user_id = update.effective_user.id
    args = context.args
    if not args:
        await update.message.reply_text("Usage: `/removewallet <address>`", parse_mode="Markdown")
        return
    address = args[0]
    removed = remove_wallet(user_id, address)
    if removed:
        await update.message.reply_text(f"✅ Removed `{fmt_addr(address)}` from tracking.", parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Wallet not found in your list.", parse_mode="Markdown")


async def track_wallets_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Analyze all tracked wallets."""
    query = update.callback_query
    is_callback = query is not None

    if is_callback:
        await query.answer()
        user_id = query.from_user.id
        send = query.edit_message_text
    else:
        user_id = update.effective_user.id
        send = update.message.reply_text

    wallets = get_wallets(user_id)
    if not wallets:
        await send(
            "👛 No wallets tracked yet.\nUse `/addwallet` to start tracking.",
            parse_mode="Markdown"
        )
        return

    await send(f"⏳ Analyzing {len(wallets)} wallet(s)...")

    results = await track_multiple_wallets(wallets)

    if not results:
        await send("❌ Failed to analyze wallets.", parse_mode="Markdown")
        return

    lines = [f"👛 *WALLET ANALYSIS REPORT*\n{divider()}"]

    for r in results:
        if r.get("error"):
            lines.append(f"\n❌ `{fmt_addr(r.get('address', '?'))}`: {r['error']}")
            continue

        behavior = r.get("behavior", {})
        chain = r.get("chain", "?")
        addr = r.get("address", "?")

        smart_badge = "🧠 Smart Money" if behavior.get("is_smart_money") else ""
        
        if chain == "ethereum":
            balance_str = f"ETH: `{r.get('eth_balance', 0):.4f}` (~`{fmt_usd(r.get('eth_value_usd', 0))}`)"
        elif chain == "solana":
            balance_str = f"SOL: `{r.get('sol_balance', 0):.4f}` (~`{fmt_usd(r.get('sol_value_usd', 0))}`)"
        else:
            balance_str = "Balance: N/A"

        lines.append(
            f"\n🔍 `{fmt_addr(addr)}` {smart_badge}\n"
            f"  Chain: `{chain}` | Pattern: _{behavior.get('pattern', '?')}_\n"
            f"  {balance_str}\n"
            f"  Tokens: `{behavior.get('unique_tokens', 0)}` | TXs: `{behavior.get('tx_frequency', 0)}`\n"
            f"  Activity Score: `{behavior.get('activity_score', 0)}/100`\n"
            f"  Est. P&L: `{fmt_pct(behavior.get('estimated_pnl_pct', 0))}`\n"
            f"  [View on Explorer]({r.get('explorer_url', '#')})"
        )

    lines.append(f"\n{divider()}\n_Data from on-chain sources_")

    keyboard = [[InlineKeyboardButton("🔄 Re-analyze", callback_data="wallets_analyze")]]
    try:
        await send("\n".join(lines), parse_mode="Markdown",
                   reply_markup=InlineKeyboardMarkup(keyboard),
                   disable_web_page_preview=True)
    except Exception:
        await send("\n".join(lines[:15]), parse_mode="Markdown", disable_web_page_preview=True)


async def wallet_input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle raw text input for wallet addresses."""
    user_id = update.effective_user.id

    if not is_waiting_for_wallet(user_id):
        return

    text = update.message.text.strip()

    if text == "/cancel":
        set_waiting_for_wallet(user_id, False)
        await update.message.reply_text("❌ Cancelled.")
        return

    # Basic validation
    is_eth = text.startswith("0x") and len(text) == 42
    is_sol = len(text) >= 32 and len(text) <= 44 and text.isalnum()

    if not is_eth and not is_sol:
        await update.message.reply_text(
            "❌ Invalid address format.\n"
            "ETH: must start with `0x` and be 42 chars.\n"
            "Solana: 32-44 alphanumeric chars.",
            parse_mode="Markdown"
        )
        return

    set_waiting_for_wallet(user_id, False)
    success = add_wallet(user_id, text)

    if not success:
        wallets = get_wallets(user_id)
        if len(wallets) >= 10:
            await update.message.reply_text("❌ Max 10 wallets. Remove one first.")
        else:
            await update.message.reply_text("⚠️ This wallet is already in your list.")
        return

    msg = await update.message.reply_text(f"✅ Added `{fmt_addr(text)}`\n⏳ Analyzing...", parse_mode="Markdown")

    result = await analyze_wallet(text)

    if result.get("error"):
        await msg.edit_text(f"✅ Added wallet.\n⚠️ Analysis: {result['error']}")
        return

    behavior = result.get("behavior", {})
    chain = result.get("chain", "?")
    smart = "🧠 *Smart Money detected!*\n" if behavior.get("is_smart_money") else ""

    if chain == "ethereum":
        balance_str = f"ETH: `{result.get('eth_balance', 0):.4f}` (~`{fmt_usd(result.get('eth_value_usd', 0))}`)"
    else:
        balance_str = f"SOL: `{result.get('sol_balance', 0):.4f}` (~`{fmt_usd(result.get('sol_value_usd', 0))}`)"

    summary = (
        f"✅ *Wallet Added & Analyzed*\n{divider()}\n"
        f"{smart}"
        f"Address: `{fmt_addr(text)}`\n"
        f"Chain: `{chain}`\n"
        f"{balance_str}\n"
        f"Pattern: _{behavior.get('pattern', '?')}_\n"
        f"Tokens: `{behavior.get('unique_tokens', 0)}` | TXs: `{behavior.get('tx_frequency', 0)}`\n"
        f"Activity: `{behavior.get('activity_score', 0)}/100`\n"
        f"[View Explorer]({result.get('explorer_url', '#')})"
    )
    await msg.edit_text(summary, parse_mode="Markdown", disable_web_page_preview=True)
