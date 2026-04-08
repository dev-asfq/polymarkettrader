"""Formatting helpers for Telegram messages."""

from typing import Optional


def fmt_usd(value: float) -> str:
    if abs(value) >= 1_000_000_000:
        return f"${value/1_000_000_000:.2f}B"
    elif abs(value) >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    elif abs(value) >= 1_000:
        return f"${value/1_000:.1f}K"
    else:
        return f"${value:.2f}"


def fmt_pct(value: float) -> str:
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.1f}%"


def fmt_addr(addr: str) -> str:
    if len(addr) > 12:
        return f"{addr[:6]}...{addr[-4:]}"
    return addr


def score_emoji(score: int) -> str:
    if score >= 90:
        return "🔥"
    elif score >= 80:
        return "💎"
    elif score >= 70:
        return "✅"
    elif score >= 60:
        return "⚡"
    else:
        return "⚠️"


def direction_emoji(direction: str) -> str:
    return "🟢" if direction.upper() in ("BUY", "LONG", "CALL") else "🔴"


def chain_emoji(chain: str) -> str:
    chain = chain.lower()
    return {
        "ethereum": "⟠",
        "eth": "⟠",
        "solana": "◎",
        "sol": "◎",
        "base": "🔵",
        "arbitrum": "🔷",
        "polygon": "🟣",
        "bnb": "🟡",
        "bsc": "🟡",
    }.get(chain, "🔗")


def divider() -> str:
    return "─" * 30
