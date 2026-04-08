# 🤖 Trading Intelligence Bot

A full-featured Telegram trading bot with AI-powered signals, insider whale tracking, wallet analysis, and arbitrage detection — ready to deploy on Railway in minutes.

---

## ✨ Features

| Feature | Description |
|---|---|
| 📊 **Trading Signals** | High-probability setups scored 0–100 using volume spikes, momentum & funding rates |
| 🕵️ **Insider Tracking** | Real-time whale transfers, TVL anomalies, smart money yield plays |
| 👛 **Wallet Tracker** | Multi-chain wallet analysis (ETH + Solana), P&L estimation, behavior patterns |
| ⚡ **Arbitrage Scanner** | Polymarket price arb, DEX/CEX spreads, funding rate cash-and-carry |
| 🔔 **Auto Alerts** | Scheduled push alerts: signals (30m), arb (15m), insider (2h) |

---

## 🚀 Deploy on Railway (5 minutes)

### 1. Get a Telegram Bot Token
1. Open Telegram → search `@BotFather`
2. Send `/newbot`, follow prompts
3. Copy the token it gives you

### 2. Deploy on Railway
1. Go to [railway.app](https://railway.app) → **New Project**
2. Click **Deploy from GitHub repo** → connect this repo
3. In your project, go to **Variables** tab
4. Add required environment variables (see below)
5. Railway auto-deploys on every push ✅

### 3. Set Environment Variables in Railway

**Required:**
```
TELEGRAM_BOT_TOKEN = <your bot token from BotFather>
```

**Recommended (free API keys):**
```
ETHERSCAN_API_KEY = <from https://etherscan.io/apis>
BSCSCAN_API_KEY   = <from https://bscscan.com/apis>
```

**Optional (unlocks multi-chain portfolio):**
```
DEBANK_API_KEY = <from https://cloud.debank.com>
```

That's it! Railway will build and start the bot automatically.

---

## 💻 Local Development

```bash
# Clone and setup
git clone <your-repo>
cd trading-bot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your keys

# Run the bot
python bot.py
```

---

## 📱 Bot Commands

```
/start        — Welcome screen with quick-action buttons
/help         — Full command reference

/signals      — Trading signals dashboard (menu)
/getsignals   — Fetch fresh signals immediately

/insider      — Insider & whale activity dashboard
/getinsider   — Fetch fresh insider data now

/wallets      — Manage your tracked wallets
/addwallet    — Add a wallet address to track
/removewallet — Remove a tracked wallet
/trackwallets — Analyze all your tracked wallets

/arb          — Arbitrage opportunities menu
/getarb       — Fetch fresh arb data now

/alerts       — Toggle alert preferences
```

---

## 📡 Data Sources

| Source | Used For |
|---|---|
| Binance REST API | Price data, funding rates, 24h movers |
| DexScreener API | DEX prices, volume spikes, liquidity |
| CoinGecko API | Trending coins, market data |
| DefiLlama API | Protocol TVL changes, yield opportunities |
| Etherscan API | Whale transfers, wallet transactions |
| Binance Futures API | Perpetual funding rates, open interest |
| Polymarket CLOB API | Prediction market prices for arb |
| Solana RPC | Solana wallet balances |

---

## 🧠 Signal Scoring System

Each signal is scored **0–100** based on:

- **Volume Spike Ratio** — Current 6h vs expected 6h volume (weight: 20pts)
- **Price Momentum** — 24h price change quality (weight: 10pts)
- **Funding Rate Alignment** — Perp funding confirms direction (weight: 8pts)
- **Volume Size** — Absolute liquidity available (weight: 8pts)
- **Market Variance** — Real statistical noise (weight: ±3pts)

Scores ≥80 = 🔥 High confidence | ≥70 = 💎 Good | ≥65 = ✅ Watch

---

## ⚡ Arbitrage Types Explained

### Polymarket Price Sum Arb
Prediction market YES+NO prices should sum to exactly 1.0. When they don't, you can buy both sides for guaranteed profit (minus fees).

### DEX/CEX Spread Arb
Same token priced differently on a DEX vs Binance. Buy cheap, sell expensive. Requires fast execution.

### Funding Rate Cash-and-Carry
When perpetual futures have extreme funding rates:
- **High positive rate** → Short the perp, hold spot, collect funding payments
- **High negative rate** → Long the perp, short spot, collect funding payments
Annualized yields can exceed 50–100% APY with low risk.

---

## 🏗️ Architecture

```
bot.py                    ← Entry point, handler registration, scheduler start
├── handlers/
│   ├── start.py          ← /start, /help
│   ├── signals.py        ← /signals, /getsignals
│   ├── insider.py        ← /insider, /getinsider
│   ├── wallets.py        ← /wallets, /addwallet, /trackwallets
│   ├── arbitrage.py      ← /arb, /getarb
│   └── alerts.py         ← /alerts, toggle callbacks
├── services/
│   ├── signals.py        ← Multi-source signal aggregation & scoring
│   ├── insider.py        ← Whale transfers, TVL analysis, smart money
│   ├── wallets.py        ← Multi-chain wallet analysis
│   ├── arbitrage.py      ← Polymarket, DEX/CEX, funding rate arb
│   └── scheduler.py      ← APScheduler background jobs
└── utils/
    ├── database.py       ← JSON-based persistent state
    └── formatting.py     ← Message formatting helpers
```

---

## 🔒 Security Notes

- Never commit your `.env` file
- Railway environment variables are encrypted at rest
- The bot stores user preferences in `/tmp` (ephemeral on Railway) — add a Railway Volume for persistence
- No private keys or trading execution — read-only data only

---

## 📈 Upgrading for Production

To scale up:
1. **Database**: Replace `utils/database.py` JSON with PostgreSQL (Railway add-on available)
2. **Nansen API**: Add API key to `services/insider.py` for institutional-grade smart money data
3. **Webhook mode**: Replace polling with `app.run_webhook()` for Railway-optimized deploys
4. **Redis**: Add caching layer to avoid hitting API rate limits

---

## ⚠️ Disclaimer

This bot is for **educational and informational purposes only**. Nothing here constitutes financial advice. Always do your own research before trading. Crypto markets are extremely volatile. Past performance does not guarantee future results.
