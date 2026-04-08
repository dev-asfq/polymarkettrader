"""
Simple persistent state management using JSON files.
For production, swap with PostgreSQL or Redis.
"""

import json
import os
import threading
from typing import Any, Dict, List, Optional
from datetime import datetime

DB_PATH = os.environ.get("DB_PATH", "/tmp/trading_bot_db.json")
_lock = threading.Lock()


def _load() -> Dict:
    if not os.path.exists(DB_PATH):
        return {"users": {}, "wallets": {}, "alerts": {}}
    try:
        with open(DB_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return {"users": {}, "wallets": {}, "alerts": {}}


def _save(data: Dict) -> None:
    with open(DB_PATH, "w") as f:
        json.dump(data, f, indent=2, default=str)


def get_user(user_id: int) -> Dict:
    with _lock:
        db = _load()
        uid = str(user_id)
        if uid not in db["users"]:
            db["users"][uid] = {
                "id": user_id,
                "alerts_enabled": True,
                "signal_alerts": True,
                "insider_alerts": True,
                "arb_alerts": True,
                "wallet_alerts": True,
                "min_signal_score": 70,
                "joined": datetime.now().isoformat()
            }
            _save(db)
        return db["users"][uid]


def update_user(user_id: int, data: Dict) -> None:
    with _lock:
        db = _load()
        uid = str(user_id)
        if uid not in db["users"]:
            get_user(user_id)
            db = _load()
        db["users"][uid].update(data)
        _save(db)


def get_all_users() -> List[Dict]:
    with _lock:
        db = _load()
        return list(db["users"].values())


def get_wallets(user_id: int) -> List[str]:
    with _lock:
        db = _load()
        return db["wallets"].get(str(user_id), [])


def add_wallet(user_id: int, address: str) -> bool:
    with _lock:
        db = _load()
        uid = str(user_id)
        if uid not in db["wallets"]:
            db["wallets"][uid] = []
        if address.lower() in [w.lower() for w in db["wallets"][uid]]:
            return False
        if len(db["wallets"][uid]) >= 10:
            return False
        db["wallets"][uid].append(address)
        _save(db)
        return True


def remove_wallet(user_id: int, address: str) -> bool:
    with _lock:
        db = _load()
        uid = str(user_id)
        wallets = db["wallets"].get(uid, [])
        new_wallets = [w for w in wallets if w.lower() != address.lower()]
        if len(new_wallets) == len(wallets):
            return False
        db["wallets"][uid] = new_wallets
        _save(db)
        return True


def set_waiting_for_wallet(user_id: int, waiting: bool) -> None:
    update_user(user_id, {"waiting_for_wallet": waiting})


def is_waiting_for_wallet(user_id: int) -> bool:
    user = get_user(user_id)
    return user.get("waiting_for_wallet", False)
