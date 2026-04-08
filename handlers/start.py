"""Start and help command handlers."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from utils.database import get_user


WELCOME_MSG = """
🤖 *Trading Intelligence Bot*

Your all-in-one crypto trading assistant powered by real on-chain data.

*🔥 Features:*
• `/signals` — High-probability trade setups
• `/insider` — Whale & insider activity
• `/wallets` — Track smart money wallets
• `/arb` — Arbitrage opportunities
• `/alerts` — Manage your alerts

*📡 Auto Alerts:*
Signals every 30min | Arb every 15min | Insider every 2h

Type `/help` for full command list.
"""

HELP_MSG = """
📖 *Full Command Reference*

*Trading Signals*
`/signals` — View current signals dashboard
`/getsignals` — Fetch fresh signals now

*Insider Tracking*
`/insider` — Insider/whale activity dashboard
`/getinsider` — Fetch fresh insider data

*Wallet Tracking*
`/wallets` — Manage tracked wallets
`/addwallet` — Add a wallet to track
`/removewallet <addr>` — Remove a wallet
`/trackwallets` — Analyze all tracked wallets

*Arbitrage*
`/arb` — Arbitrage opportunities dashboard
`/getarb` — Fetch fresh arb data

*Settings*
`/alerts` — Toggle alert types on/off

*Supported Networks:*
Ethereum, BSC, Solana, Base, Arbitrum, Polygon

*Data Sources:*
Binance, DexScreener, CoinGecko, DefiLlama, Etherscan, Polymarket, Binance Futures
"""


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    get_user(user.id)  # Initialize user in DB

    keyboard = [
        [
            InlineKeyboardButton("📊 Signals", callback_data="signals_fetch"),
            InlineKeyboardButton("🕵️ Insider", callback_data="insider_fetch"),
        ],
        [
            InlineKeyboardButton("⚡ Arbitrage", callback_data="arb_fetch"),
            InlineKeyboardButton("👛 Wallets", callback_data="wallets_menu"),
        ],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(WELCOME_MSG, parse_mode="Markdown", reply_markup=markup)


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_MSG, parse_mode="Markdown")
