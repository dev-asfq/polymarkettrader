"""
Wallet Tracking & Analysis Service
- Multi-chain wallet analysis (ETH, BSC, Polygon, Base, Arbitrum)
- Recent transactions with USD values
- P&L estimation
- Token holdings
- Behavior pattern analysis
"""

import aiohttp
import asyncio
import logging
import os
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

ETHERSCAN_KEY = os.environ.get("ETHERSCAN_API_KEY", "")
BSCSCAN_KEY = os.environ.get("BSCSCAN_API_KEY", "")
DEBANK_KEY = os.environ.get("DEBANK_API_KEY", "")

CHAINS = {
    "ethereum": {
        "api": "https://api.etherscan.io/api",
        "key": ETHERSCAN_KEY,
        "native": "ETH",
        "explorer": "https://etherscan.io/address/",
    },
    "bsc": {
        "api": "https://api.bscscan.com/api",
        "key": BSCSCAN_KEY,
        "native": "BNB",
        "explorer": "https://bscscan.com/address/",
    },
}


def is_valid_eth_address(address: str) -> bool:
    return (
        address.startswith("0x") and
        len(address) == 42 and
        all(c in "0123456789abcdefABCDEF" for c in address[2:])
    )


def is_valid_sol_address(address: str) -> bool:
    return len(address) >= 32 and len(address) <= 44 and address.isalnum()


async def fetch_json(session: aiohttp.ClientSession, url: str, params: dict = None) -> Optional[dict]:
    try:
        async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=12)) as resp:
            if resp.status == 200:
                return await resp.json()
    except Exception as e:
        logger.warning(f"Fetch failed {url}: {e}")
    return None


async def get_eth_wallet_info(address: str) -> Dict:
    """Fetch ETH wallet balance, recent transactions and token holdings."""
    async with aiohttp.ClientSession() as session:
        # Get ETH balance
        balance_params = {
            "module": "account",
            "action": "balance",
            "address": address,
            "tag": "latest",
            "apikey": ETHERSCAN_KEY or "YourApiKeyToken"
        }
        bal_data = await fetch_json(session, "https://api.etherscan.io/api", balance_params)

        eth_balance = 0
        if bal_data and bal_data.get("status") == "1":
            eth_balance = int(bal_data.get("result", 0)) / 1e18

        # Get recent transactions
        tx_params = {
            "module": "account",
            "action": "txlist",
            "address": address,
            "startblock": 0,
            "endblock": 99999999,
            "page": 1,
            "offset": 20,
            "sort": "desc",
            "apikey": ETHERSCAN_KEY or "YourApiKeyToken"
        }
        tx_data = await fetch_json(session, "https://api.etherscan.io/api", tx_params)
        transactions = []
        if tx_data and tx_data.get("status") == "1":
            for tx in tx_data.get("result", [])[:10]:
                val_eth = int(tx.get("value", 0)) / 1e18
                transactions.append({
                    "hash": tx.get("hash", ""),
                    "from": tx.get("from", ""),
                    "to": tx.get("to", ""),
                    "value_eth": val_eth,
                    "value_usd": val_eth * 3500,
                    "timestamp": datetime.fromtimestamp(int(tx.get("timeStamp", 0))).strftime("%Y-%m-%d %H:%M"),
                    "direction": "OUT" if tx.get("from", "").lower() == address.lower() else "IN",
                    "gas_used": int(tx.get("gasUsed", 0)),
                    "is_error": tx.get("isError", "0") == "1",
                })

        # Get ERC20 token transfers
        erc20_params = {
            "module": "account",
            "action": "tokentx",
            "address": address,
            "page": 1,
            "offset": 20,
            "sort": "desc",
            "apikey": ETHERSCAN_KEY or "YourApiKeyToken"
        }
        erc20_data = await fetch_json(session, "https://api.etherscan.io/api", erc20_params)
        token_txs = []
        tokens_seen = set()
        if erc20_data and erc20_data.get("status") == "1":
            for tx in erc20_data.get("result", [])[:15]:
                sym = tx.get("tokenSymbol", "?")
                decimals = int(tx.get("tokenDecimal", 18))
                val = int(tx.get("value", 0)) / (10 ** decimals)
                token_txs.append({
                    "symbol": sym,
                    "value": val,
                    "direction": "OUT" if tx.get("from", "").lower() == address.lower() else "IN",
                    "timestamp": datetime.fromtimestamp(int(tx.get("timeStamp", 0))).strftime("%Y-%m-%d %H:%M"),
                })
                tokens_seen.add(sym)

        return {
            "address": address,
            "chain": "ethereum",
            "eth_balance": eth_balance,
            "eth_value_usd": eth_balance * 3500,
            "transactions": transactions,
            "token_transactions": token_txs,
            "unique_tokens": list(tokens_seen),
            "tx_count": len(transactions),
            "explorer_url": f"https://etherscan.io/address/{address}",
        }


async def get_debank_portfolio(address: str) -> Dict:
    """
    Use DeBank API for multi-chain portfolio (requires free API key).
    Falls back to ETH-only without key.
    """
    if not DEBANK_KEY:
        return {}

    async with aiohttp.ClientSession() as session:
        headers = {"AccessKey": DEBANK_KEY}
        data = await fetch_json(
            session,
            f"https://pro-openapi.debank.com/v1/user/total_balance?id={address}",
            headers=headers
        )
        if data:
            return {
                "total_usd": data.get("total_usd_value", 0),
                "chains": data.get("chain_list", []),
            }
    return {}


async def analyze_wallet_behavior(transactions: List[Dict], token_txs: List[Dict]) -> Dict:
    """Analyze wallet trading patterns."""
    if not transactions:
        return {"pattern": "No data", "score": 0}

    total_out = sum(t["value_eth"] for t in transactions if t["direction"] == "OUT")
    total_in = sum(t["value_eth"] for t in transactions if t["direction"] == "IN")

    # Token diversity
    token_types = set(t["symbol"] for t in token_txs)

    # Activity frequency
    activity_score = min(100, len(transactions) * 5)

    # P&L estimate (simplified)
    pnl_pct = ((total_in - total_out) / max(total_out, 0.001)) * 100 if total_out else 0

    pattern = "Unknown"
    if len(token_types) > 10:
        pattern = "Active DeFi Trader"
    elif len(token_types) > 5:
        pattern = "Mid DeFi User"
    elif total_out > 10:
        pattern = "Whale Mover"
    elif len(transactions) > 50:
        pattern = "Active Trader"
    else:
        pattern = "Occasional User"

    return {
        "pattern": pattern,
        "total_sent_eth": total_out,
        "total_received_eth": total_in,
        "estimated_pnl_pct": pnl_pct,
        "unique_tokens": len(token_types),
        "tx_frequency": len(transactions),
        "activity_score": activity_score,
        "is_smart_money": activity_score > 70 and len(token_types) > 5,
    }


async def analyze_wallet(address: str) -> Dict:
    """Full wallet analysis pipeline."""
    address = address.strip()

    if is_valid_eth_address(address):
        wallet_data = await get_eth_wallet_info(address)
        debank = await get_debank_portfolio(address)
        if debank:
            wallet_data["total_portfolio_usd"] = debank.get("total_usd", wallet_data.get("eth_value_usd", 0))
            wallet_data["chains"] = debank.get("chains", [])

        behavior = await analyze_wallet_behavior(
            wallet_data.get("transactions", []),
            wallet_data.get("token_transactions", [])
        )
        wallet_data["behavior"] = behavior
        return wallet_data
    elif is_valid_sol_address(address):
        return await get_sol_wallet_info(address)
    else:
        return {"error": "Invalid address format. Must be ETH (0x...) or Solana address."}


async def get_sol_wallet_info(address: str) -> Dict:
    """Fetch Solana wallet info via public RPC."""
    async with aiohttp.ClientSession() as session:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getBalance",
            "params": [address]
        }
        try:
            async with session.post(
                "https://api.mainnet-beta.solana.com",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                data = await resp.json()
                lamports = data.get("result", {}).get("value", 0)
                sol_balance = lamports / 1e9
                return {
                    "address": address,
                    "chain": "solana",
                    "sol_balance": sol_balance,
                    "sol_value_usd": sol_balance * 170,
                    "explorer_url": f"https://solscan.io/account/{address}",
                    "transactions": [],
                    "token_transactions": [],
                    "behavior": {"pattern": "Solana Wallet", "activity_score": 0},
                }
        except Exception as e:
            return {"error": f"Solana RPC error: {e}"}


async def track_multiple_wallets(addresses: List[str]) -> List[Dict]:
    """Analyze multiple wallets concurrently."""
    tasks = [analyze_wallet(addr) for addr in addresses]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if not isinstance(r, Exception)]
