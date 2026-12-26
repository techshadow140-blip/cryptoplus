"""
╔══════════════════════════════════════════════════════════════════════════════╗
║              CRYPTO PLUS v1.0 — ULTIMATE PROFESSIONAL EDITION                ║
║                                                                              ║
║  AI-Powered Crypto Signal Bot with Mini App for Telegram                    ║
║  ~ Completely Free, Feature-Rich, Production-Ready ~                        ║
║                                                                              ║
║  Features:                                                                   ║
║  📊 Market Tracker — Real-time prices, 24h change, market cap               ║
║  💼 Portfolio Tracker — Track your crypto investments                       ║
║  🔔 Price Alerts — Automatic alert system with Mini App                    ║
║  📱 Mini App — Full-featured web app integrated with Telegram               ║
║  📋 Full Professional Reports /report <coin>                                ║
║  🎯 BUY / SELL / HOLD signals — FIRST LINE, BOLD, IMMEDIATE                  ║
║  🧠 Technical Indicators: RSI, MACD, EMA, Volume, BB                        ║
║  ⚡ Risk Assessment: Stop-Loss, R:R Ratio, Confidence Score                  ║
║  🔮 Price Predictor — AI-powered price predictions                          ║
║  🔬 Deep Analyzer — Advanced technical analysis engine                     ║
║  📡 Auto Signal Sender — Automated signal broadcasting                     ║
║  🏆 17,500+ coins indexed via CoinGecko                                    ║
║  🆓 Unlimited free access for everyone                                       ║
║  🛡️ Admin commands | Broadcast | User management                           ║
║                                                                              ║
║  Developed by Eren                                                          ║
║              
╚══════════════════════════════════════════════════════════════════════════════╝

Developed by Eren
"""

import os
import re
import json
import time
import random
import sqlite3
import asyncio
import logging
import hashlib
import threading
import sys
import io
import math
import base64
from io import BytesIO
from pathlib import Path
from datetime import datetime, date, timedelta
from typing import Optional, Dict, Any, List, Tuple, Union
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
import websockets
import uvicorn

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Bot,
)
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    Defaults,
    filters,
)
from telegram.constants import ParseMode

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY", "")
ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0"))
FREE_SIGNALS_PER_DAY = int(os.getenv("FREE_SIGNALS_PER_DAY", "999999"))
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-4o-mini")
AI_TEMPERATURE = float(os.getenv("AI_TEMPERATURE", "0.7"))
AI_MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "800"))
COINGECKO_API_TIMEOUT = int(os.getenv("COINGECKO_API_TIMEOUT", "30"))

# Mini App Configuration
MINI_APP_URL = os.getenv("MINI_APP_URL", "")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "")
TELEGRAM_WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "")
BINANCE_REST_URL = os.getenv("BINANCE_REST_URL", "https://api.binance.com").rstrip("/")
BINANCE_REST_FALLBACK_URL = os.getenv("BINANCE_REST_FALLBACK_URL", "https://data-api.binance.vision").rstrip("/")
BINANCE_WS_URL = os.getenv("BINANCE_WS_URL", "wss://data-stream.binance.vision").rstrip("/")
COINGECKO_BASE_URL = os.getenv("COINGECKO_BASE_URL", "https://api.coingecko.com/api/v3").rstrip("/")
COINPAPRIKA_API_URL = os.getenv("COINPAPRIKA_API_URL", "https://api.coinpaprika.com/v1").rstrip("/")
COINMARKETCAP_API_URL = os.getenv("COINMARKETCAP_API_URL", "https://pro-api.coinmarketcap.com").rstrip("/")
COINMARKETCAP_KEYLESS_URL = os.getenv("COINMARKETCAP_KEYLESS_URL", "https://pro-api.coinmarketcap.com/public-api").rstrip("/")
COINMARKETCAP_API_KEY = os.getenv("COINMARKETCAP_API_KEY", "")
TOP_SIGNALS_ENABLED = os.getenv("TOP_SIGNALS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
TOP_SIGNAL_MIN_SECONDS = max(10, int(os.getenv("TOP_SIGNAL_MIN_SECONDS", "300")))
TOP_SIGNAL_MAX_SECONDS = max(TOP_SIGNAL_MIN_SECONDS, int(os.getenv("TOP_SIGNAL_MAX_SECONDS", "300")))
CRYPTOPULSE_API_URL = os.getenv("CRYPTOPULSE_API_URL", "http://localhost:3000").rstrip("/")
INTERNAL_API_SECRET = os.getenv("INTERNAL_API_SECRET", "")
CORS_ORIGINS = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()]


def md_escape(text: Any) -> str:
    """Escape characters that break Telegram legacy Markdown."""
    return str(text).replace("\\", "\\\\").replace("*", "\\*").replace("_", "\\_").replace("`", "\\`").replace("[", "\\[").replace("]", "\\]")


def clean_symbol(value: Any) -> str:
    """Reduce user input to a safe ticker symbol (alphanumerics only)."""
    return re.sub(r"[^A-Za-z0-9]", "", str(value or "")).upper()

# Razorpay Configuration (Optional - for premium features)
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")

BASE_DIR = Path(__file__).parent.resolve()
COINS_JSON_PATH = BASE_DIR / "coingecko_coins.json"
DB_PATH = BASE_DIR / "crypto_plus.db"
LOG_DIR = BASE_DIR / "logs"
CACHE_DIR = BASE_DIR / "cache"
INDEX_HTML_PATH = BASE_DIR / "index.html"

for _name in ("stdout", "stderr"):
    _stream = getattr(sys, _name)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        try:
            setattr(sys, _name, io.TextIOWrapper(_stream.buffer, encoding="utf-8", errors="replace"))
        except Exception:
            pass

LOG_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler(LOG_DIR / f"crypto_plus_{datetime.now():%Y%m%d}.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("CRYPTO_PLUS")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)


# ═══════════════════════════════════════════════════════════════════════════
# ENUMS & DATACLASSES
# ═══════════════════════════════════════════════════════════════════════════

class Signal(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"

    @property
    def emoji(self) -> str:
        return {Signal.BUY: "🟢", Signal.SELL: "🔴", Signal.HOLD: "🟡"}[self]

    @property
    def arrow(self) -> str:
        return {Signal.BUY: "📈", Signal.SELL: "📉", Signal.HOLD: "➡️"}[self]


class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class TrendDirection(Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"
    STRONGLY_BULLISH = "STRONGLY BULLISH"
    STRONGLY_BEARISH = "STRONGLY BEARISH"


@dataclass
class TechnicalIndicators:
    rsi: float = 50.0
    macd: str = "NEUTRAL"
    volume_trend: str = "NEUTRAL"
    bb_position: str = "MIDDLE"
    support_level: str = ""
    resistance_level: str = ""
    stop_loss: str = ""
    risk_reward_ratio: float = 0.0
    confidence_score: float = 0.0

    def summary(self) -> str:
        rsi_status = "🟢 Overbought" if self.rsi > 70 else ("🔴 Oversold" if self.rsi < 30 else "⚪ Neutral")
        macd_emoji = "🟢" if self.macd == "BULLISH" else ("🔴" if self.macd == "BEARISH" else "⚪")
        vol_emoji = "📈" if self.volume_trend == "INCREASING" else ("📉" if self.volume_trend == "DECREASING" else "➡️")
        bb_label = {"UPPER": "Upper (Overextended)", "MIDDLE": "Middle (Fair Value)", "LOWER": "Lower (Oversold)"}.get(self.bb_position, "Middle")
        return (
            f"📊 **Technical Indicators:**\n"
            f"• **RSI (14):** `{self.rsi:.1f}` — {rsi_status}\n"
            f"• **MACD:** {macd_emoji} `{self.macd}`\n"
            f"• **Volume:** {vol_emoji} `{self.volume_trend}`\n"
            f"• **Bollinger Bands:** `{bb_label}`\n"
            f"• **Support:** `{self.support_level}`\n"
            f"• **Resistance:** `{self.resistance_level}`\n"
            f"• **Stop-Loss:** `{self.stop_loss}`\n"
            f"• **R:R Ratio:** `{self.risk_reward_ratio:.2f}`\n"
            f"• **Confidence:** `{self.confidence_score:.1f}%`"
        )


# ═══════════════════════════════════════════════════════════════════════════
# DATABASE MANAGER
# ═══════════════════════════════════════════════════════════════════════════

class DatabaseManager:
    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self._local = threading.local()

    def get_connection(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
            self._local.conn.execute("PRAGMA busy_timeout=5000")
            self._local.conn.execute("PRAGMA foreign_keys=ON")
        return self._local.conn

    def initialize(self):
        conn = self.get_connection()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                total_signals INTEGER DEFAULT 0,
                auto_signals INTEGER DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS signal_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                signal_date TEXT,
                usage_count INTEGER DEFAULT 0,
                UNIQUE(user_id, signal_date)
            );

            CREATE TABLE IF NOT EXISTS portfolio (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                coin TEXT,
                amount REAL,
                buy_price REAL,
                notes TEXT DEFAULT '',
                added_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                coin TEXT,
                target_price REAL,
                direction TEXT DEFAULT 'above',
                created_at TEXT DEFAULT (datetime('now')),
                triggered INTEGER DEFAULT 0,
                recurring INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS requested_coins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                coin_name TEXT,
                count INTEGER DEFAULT 1,
                UNIQUE(coin_name)
            );
        """)
        conn.commit()
        user_columns = [row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()]
        if "auto_signals" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN auto_signals INTEGER DEFAULT 1")
            conn.commit()

    def get_or_create_user(self, user_id: int, username: str = "", first_name: str = "") -> dict:
        conn = self.get_connection()
        cur = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        if row:
            return dict(row)
        conn.execute(
            "INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)",
            (user_id, username, first_name),
        )
        conn.commit()
        cur = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return dict(cur.fetchone())

    def check_signal_limit(self, user_id: int) -> Tuple[bool, int, int, int]:
        limit = FREE_SIGNALS_PER_DAY
        today = date.today().isoformat()
        conn = self.get_connection()
        cur = conn.execute(
            "SELECT usage_count FROM signal_usage WHERE user_id = ? AND signal_date = ?",
            (user_id, today),
        )
        row = cur.fetchone()
        used = row["usage_count"] if row else 0
        allowed = used < limit
        return allowed, used, limit, limit - used

    def increment_signal_usage(self, user_id: int):
        today = date.today().isoformat()
        conn = self.get_connection()
        conn.execute(
            """INSERT INTO signal_usage (user_id, signal_date, usage_count) VALUES (?, ?, 1)
               ON CONFLICT(user_id, signal_date) DO UPDATE SET usage_count = usage_count + 1""",
            (user_id, today),
        )
        conn.execute("UPDATE users SET total_signals = total_signals + 1 WHERE user_id = ?", (user_id,))
        conn.commit()

    def get_portfolio(self, user_id: int) -> list:
        conn = self.get_connection()
        cur = conn.execute("SELECT * FROM portfolio WHERE user_id = ? ORDER BY added_at DESC", (user_id,))
        return [dict(r) for r in cur.fetchall()]

    def add_portfolio_item(self, user_id: int, coin: str, amount: float, buy_price: float, notes: str = "") -> int:
        conn = self.get_connection()
        cur = conn.execute(
            "INSERT INTO portfolio (user_id, coin, amount, buy_price, notes) VALUES (?, ?, ?, ?, ?)",
            (user_id, coin.upper(), amount, buy_price, notes),
        )
        conn.commit()
        return int(cur.lastrowid or 0)

    def delete_portfolio_item(self, item_id: int, user_id: int) -> bool:
        conn = self.get_connection()
        cur = conn.execute("DELETE FROM portfolio WHERE id = ? AND user_id = ?", (item_id, user_id))
        conn.commit()
        return cur.rowcount > 0

    def get_alerts(self, user_id: int) -> list:
        conn = self.get_connection()
        cur = conn.execute(
            "SELECT * FROM alerts WHERE user_id = ? AND triggered = 0 ORDER BY created_at DESC",
            (user_id,),
        )
        return [dict(r) for r in cur.fetchall()]

    def add_alert(self, user_id: int, coin: str, target_price: float, direction: str = "above", recurring: int = 0) -> int:
        conn = self.get_connection()
        cur = conn.execute(
            "INSERT INTO alerts (user_id, coin, target_price, direction, recurring) VALUES (?, ?, ?, ?, ?)",
            (user_id, coin.upper(), target_price, direction, recurring),
        )
        conn.commit()
        return cur.lastrowid

    def remove_alert(self, alert_id: int, user_id: int) -> bool:
        conn = self.get_connection()
        cur = conn.execute("DELETE FROM alerts WHERE id = ? AND user_id = ?", (alert_id, user_id))
        conn.commit()
        return cur.rowcount > 0

    def increment_coin_request(self, coin_name: str):
        conn = self.get_connection()
        conn.execute(
            """INSERT INTO requested_coins (coin_name, count) VALUES (?, 1)
               ON CONFLICT(coin_name) DO UPDATE SET count = count + 1""",
            (coin_name.lower(),),
        )
        conn.commit()

    def get_top_coins_requested(self, limit: int = 10) -> list:
        conn = self.get_connection()
        cur = conn.execute("SELECT coin_name, count FROM requested_coins ORDER BY count DESC LIMIT ?", (limit,))
        return [(r["coin_name"], r["count"]) for r in cur.fetchall()]

    def get_user_count(self) -> int:
        return self.get_connection().execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def get_today_signal_count(self) -> int:
        row = self.get_connection().execute(
            "SELECT COALESCE(SUM(usage_count), 0) FROM signal_usage WHERE signal_date = ?",
            (date.today().isoformat(),),
        ).fetchone()
        return row[0]

    def get_total_signals_all_time(self) -> int:
        row = self.get_connection().execute("SELECT COALESCE(SUM(total_signals), 0) FROM users").fetchone()
        return row[0]

    def get_all_users(self) -> list:
        conn = self.get_connection()
        return [dict(r) for r in conn.execute("SELECT user_id FROM users").fetchall()]

    def set_auto_signals(self, user_id: int, enabled: bool):
        conn = self.get_connection()
        conn.execute("UPDATE users SET auto_signals = ? WHERE user_id = ?", (1 if enabled else 0, user_id))
        conn.commit()

    def get_auto_signal_users(self) -> list:
        conn = self.get_connection()
        return [dict(r) for r in conn.execute("SELECT user_id, username, first_name FROM users WHERE auto_signals = 1").fetchall()]

    def get_all_active_alerts(self) -> list:
        conn = self.get_connection()
        cur = conn.execute(
            "SELECT * FROM alerts WHERE triggered = 0 ORDER BY created_at DESC",
        )
        return [dict(r) for r in cur.fetchall()]

    def mark_alert_triggered(self, alert_id: int):
        conn = self.get_connection()
        conn.execute("UPDATE alerts SET triggered = 1 WHERE id = ?", (alert_id,))
        conn.commit()

    def reset_recurring_alert(self, alert_id: int):
        conn = self.get_connection()
        conn.execute("UPDATE alerts SET triggered = 0 WHERE id = ?", (alert_id,))
        conn.commit()


db = DatabaseManager()


# ═══════════════════════════════════════════════════════════════════════════
# COINGECKO COINS INDEX
# ═══════════════════════════════════════════════════════════════════════════

class CoinGeckoIndex:
    def __init__(self):
        self.coins: List[Dict[str, Any]] = []
        self.total_indexed: int = 0
        self._coin_map: Dict[str, Dict[str, Any]] = {}
        self._name_map: Dict[str, str] = {}
        self._symbol_map: Dict[str, List[str]] = defaultdict(list)

    def load(self) -> bool:
        path = COINS_JSON_PATH
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.coins = data if isinstance(data, list) else data.get("coins", data)
                self.total_indexed = len(self.coins)
                self._build_maps()
                logger.info(f"✅ Loaded {self.total_indexed:,} coins from {path.name}")
                return True
            except Exception as e:
                logger.error(f"❌ Failed loading {path}: {e}")
                return False
        logger.warning(f"⚠️ {path.name} not found")
        return False

    _SYMBOL_NOISE_TOKENS = (
        "wrapped", "bridged", "bridge", "peg", "old", "-ai", "ai-", "cat",
        "tomato", "garden", "ticker", "binance", "wormhole", "osmosis",
        "allbridge", "hyperlane", "neonpass", "krown", "starkgate", "opbnb",
        "eclipse", "merged", "second", "bobby", "mezo", "nova", "the-",
        "layerzero", "axelar", "multichain", "portal", "coinbase",
    )

    _CANONICAL_IDS = {
        "btc": "bitcoin", "eth": "ethereum", "sol": "solana", "xrp": "ripple",
        "doge": "dogecoin", "ada": "cardano", "dot": "polkadot",
        "avax": "avalanche-2", "link": "chainlink", "matic": "matic-network",
        "pol": "polygon-ecosystem-token", "trx": "tron", "ltc": "litecoin",
        "bch": "bitcoin-cash", "near": "near", "apt": "aptos", "arb": "arbitrum",
        "op": "optimism", "sui": "sui", "sei": "sei-network", "inj": "injective-protocol",
        "render": "render-token", "fet": "fetch-ai", "tao": "bittensor",
        "wif": "dogwifcoin", "pepe": "pepe", "shib": "shiba-inu", "tia": "celestia",
        "ton": "the-open-network", "gram": "the-open-network", "not": "notcoin",
        "trump": "official-trump", "usdc": "usd-coin", "usdt": "tether",
        "dai": "dai", "bnb": "binancecoin", "okb": "okb", "cro": "crypto-com-chain",
        "kas": "kaspa", "hype": "hyperliquid", "pump": "pump-fun", "floki": "floki",
        "bonk": "bonk", "ordi": "ordinals", "sats": "sats-ordinals", "rats": "rats",
        "melania": "melania-meme", "chillguy": "chill-guy", "bera": "berachain-bera",
        "babydoge": "baby-doge-coin", "koma": "koma-inu", "turbo": "turbo",
        "neiro": "neiro", "goat": "goatseus-maximus", "act": "act-i-the-ai-prophecy",
        "atom": "cosmos", "osmo": "osmosis", "hbar": "hedera-hashgraph",
        "theta": "theta-token", "fil": "filecoin", "imx": "immutable-x",
        "axs": "axie-infinity", "xtz": "tezos", "eos": "eos", "dym": "dymension",
        "init": "initia", "move": "movement", "jup": "jupiter", "ray": "raydium",
        "orca": "orca", "jto": "jito-governance-token", "wbtc": "wrapped-bitcoin",
        "steth": "staked-ether", "wsteth": "wrapped-steth",
        "cbeth": "coinbase-wrapped-staked-eth", "pengu": "pudgy-penguins",
        "bome": "book-of-meme", "myro": "myro", "popcat": "popcat", "spx": "spx6900",
        "fartcoin": "fartcoin", "aixbt": "aixbt", "zerebro": "zerebro",
        "virtual": "virtual-protocol", "degen": "degen-base", "mega": "megaeth",
        "grass": "grass", "xion": "xion-2", "mew": "cat-in-a-dogs-world",
        "1000sats": "1000sats-ordinals", "aave": "aave", "uni": "uniswap",
        "comp": "compound-finance", "snx": "havven", "mkr": "maker",
        "crv": "curve-dao-token", "pendle": "pendle", "gmx": "gmx", "dydx": "dydx",
        "strk": "starknet", "wld": "worldcoin-wld", "arkm": "arkham",
        "w": "wormhole", "ena": "ethena", "weeth": "wrapped-eeth",
        "ezeth": "renzo-restaked-eth", "rsr": "reserve-rights-token",
        "s": "sonic-3", "sonic": "sonic-3", "ldo": "lido-dao",
        "frax": "frax", "busd": "binance-usd",
    }

    @classmethod
    def _symbol_candidate_score(cls, coin: Dict[str, Any], query: str = "") -> float:
        cid = str(coin.get("id", "")).lower()
        name = str(coin.get("name", "")).lower()
        haystack = f"{cid} {name}"
        score = len(cid) / 100.0
        if "(" in name or ")" in name:
            score += 5.0
        words = name.split()
        if len(words) > 1:
            score += min(len(words) - 1, 4) * 1.5
        for token in cls._SYMBOL_NOISE_TOKENS:
            if token in haystack:
                score += 10.0
        q = query.strip().lower()
        if q:
            cid_words = set(re.split(r"[^a-z0-9]+", cid))
            name_words = set(re.split(r"[^a-z0-9]+", name))
            if q in cid_words or q in name_words or cid.startswith(q) or name.startswith(q):
                score -= 3.0
        return score

    def _build_maps(self):
        self._coin_map = {}
        self._name_map = {}
        symbol_candidates: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for coin in self.coins:
            cid = str(coin.get("id", "")).lower()
            name = str(coin.get("name", "")).lower()
            symbol = str(coin.get("symbol", "")).lower()
            if cid:
                self._coin_map[cid] = coin
            if name:
                self._name_map[name] = cid
            if symbol:
                symbol_candidates[symbol].append(coin)
        self._symbol_map = defaultdict(list)
        for symbol, candidates in symbol_candidates.items():
            candidates.sort(key=lambda c: self._symbol_candidate_score(c, symbol))
            self._symbol_map[symbol] = [str(c.get("id", "")).lower() for c in candidates if c.get("id")]

    def find_coin_record(self, query: str) -> Optional[Dict[str, Any]]:
        if not query:
            return None
        q = query.lower().strip().lstrip("$").replace("-usdt", "").replace("usdt", "")
        cid = self.find_coin(q)
        return self._coin_map.get(cid) if cid else None

    def find_coin(self, query: str) -> Optional[str]:
        if not query:
            return None
        q = query.lower().strip().lstrip("$").replace("-usdt", "").replace("usdt", "")
        canonical = self._CANONICAL_IDS.get(q)
        if canonical and canonical in self._coin_map:
            return canonical
        if q in self._coin_map:
            return q
        if q in self._name_map:
            return self._name_map[q]
        if q in self._symbol_map:
            return self._symbol_map[q][0]
        for name, cid in self._name_map.items():
            if q in name:
                return cid
        for sym, ids in self._symbol_map.items():
            if q in sym:
                return ids[0]
        return None

    def search(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        q = query.lower().strip()
        if not q:
            return []
        scored: List[Tuple[int, Dict[str, Any]]] = []
        for coin in self.coins:
            cid = str(coin.get("id", "")).lower()
            symbol = str(coin.get("symbol", "")).lower()
            name = str(coin.get("name", "")).lower()
            score = 0
            if cid == q or symbol == q or name == q:
                score = 0
            elif cid.startswith(q) or symbol.startswith(q) or name.startswith(q):
                score = 1
            elif q in cid or q in symbol or q in name:
                score = 2
            else:
                continue
            scored.append((score, coin))
        scored.sort(key=lambda item: (item[0], str(item[1].get("name", "")).lower()))
        return [coin for _, coin in scored[:limit]]


coins = CoinGeckoIndex()


# ═══════════════════════════════════════════════════════════════════════════
# PRICE & MARKET DATA
# ═══════════════════════════════════════════════════════════════════════════

class PriceCache:
    def __init__(self, ttl: int = 30):
        self.cache: Dict[str, Tuple[float, Any]] = {}
        self.ttl = ttl

    def get(self, key: str):
        if key in self.cache:
            ts, val = self.cache[key]
            if time.time() - ts < self.ttl:
                return val
        return None

    def set(self, key: str, value: Any):
        self.cache[key] = (time.time(), value)

    def clear(self):
        self.cache.clear()


price_cache = PriceCache(ttl=30)


async def fetch_price(symbol: str) -> Optional[float]:
    cache_key = f"price_{symbol.lower()}"
    cached = price_cache.get(cache_key)
    if cached is not None:
        return cached.get("current_price") or cached.get("usd", 0) if isinstance(cached, dict) else cached

    market = await get_coin_price(symbol)
    if market and market.get("current_price") is not None:
        price_cache.set(cache_key, market)
        return market.get("current_price")

    coin_id = coins.find_coin(symbol)
    if not coin_id:
        return None

    url = f"{COINGECKO_BASE_URL}/simple/price?ids={coin_id}&vs_currencies=usd&include_24hr_change=true&include_market_cap=true"
    headers = _coingecko_headers()

    try:
        data = await _fetch_json(url, headers=headers, timeout=COINGECKO_API_TIMEOUT)
        if coin_id in data:
            price_cache.set(cache_key, data[coin_id])
            return data[coin_id].get("usd", 0)
    except Exception as e:
        logger.warning(f"Price fetch error for {symbol}: {e}")

    return None


async def fetch_market_data(coin_id: str) -> Optional[Dict]:
    url = f"{COINGECKO_BASE_URL}/coins/{coin_id}?localization=false&tickers=false&community_data=false&developer_data=false"
    headers = {}
    if COINGECKO_API_KEY:
        headers["x-cg-demo-api-key"] = COINGECKO_API_KEY

    try:
        async with httpx.AsyncClient(timeout=COINGECKO_API_TIMEOUT) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                return resp.json()
    except Exception as e:
        logger.warning(f"Market data error for {coin_id}: {e}")

    return None


# ═══════════════════════════════════════════════════════════════════════════
# PROVIDER GATEWAY — BINANCE + COINGECKO
# ═══════════════════════════════════════════════════════════════════════════

JSON_CACHE: Dict[str, Tuple[float, Any]] = {}


async def cached_json(key: str, ttl_seconds: int, loader):
    now = time.time()
    cached = JSON_CACHE.get(key)
    if cached and cached[0] > now:
        return cached[1]
    value = await loader()
    JSON_CACHE[key] = (now + ttl_seconds, value)
    return value


async def _fetch_json(url: str, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: int = 20) -> Any:
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.get(url, params=params, headers=headers or {})
        response.raise_for_status()
        return response.json()


def _coingecko_headers() -> Dict[str, str]:
    return {"x-cg-demo-api-key": COINGECKO_API_KEY} if COINGECKO_API_KEY else {}


async def _binance_get(path: str, params: Optional[Dict[str, Any]] = None, timeout: int = 15) -> Any:
    urls = [BINANCE_REST_URL, BINANCE_REST_FALLBACK_URL]
    last_error: Optional[Exception] = None
    for base in urls:
        if not base:
            continue
        try:
            return await _fetch_json(f"{base}{path}", params=params, timeout=timeout)
        except Exception as exc:
            last_error = exc
            logger.warning(f"Binance request failed via {base}{path}: {exc}")
    if last_error:
        raise last_error
    raise RuntimeError("Binance REST endpoint is not configured")


async def _load_binance_exchange_info() -> Dict[str, Any]:
    data = await _binance_get("/api/v3/exchangeInfo", timeout=25)
    base_to_pair: Dict[str, str] = {}
    pair_to_base: Dict[str, str] = {}
    for item in data.get("symbols", []):
        if item.get("quoteAsset") != "USDT" or item.get("status") != "TRADING":
            continue
        base = str(item.get("baseAsset", "")).upper()
        pair = str(item.get("symbol", "")).upper()
        if base and pair:
            base_to_pair[base] = pair
            pair_to_base[pair] = base
    return {
        "base_to_pair": base_to_pair,
        "pair_to_base": pair_to_base,
        "symbols_count": len(base_to_pair),
        "server_time": data.get("serverTime"),
    }


async def fetch_binance_exchange_info() -> Dict[str, Any]:
    return await cached_json("binance_exchange_info", 6 * 3600, _load_binance_exchange_info)


def _normalize_asset_symbol(value: str) -> str:
    symbol = value.strip().upper().lstrip("$")
    for suffix in ("-USDT", "USDT", "/USDT"):
        if symbol.endswith(suffix):
            symbol = symbol[: -len(suffix)]
            break
    return symbol


async def binance_pair_for_symbol(value: str) -> Optional[str]:
    symbol = _normalize_asset_symbol(value)
    if not symbol:
        return None
    try:
        info = await fetch_binance_exchange_info()
        base_to_pair = info.get("base_to_pair", {})
        candidates = [symbol, f"1000{symbol}", f"1000000{symbol}", f"1M{symbol}"]
        for candidate in candidates:
            if candidate in base_to_pair:
                return base_to_pair[candidate]
        return None
    except Exception as exc:
        logger.warning(f"Binance pair lookup failed for {symbol}: {exc}")
        return f"{symbol}USDT"


async def fetch_binance_ticker(pair: str) -> Optional[Dict[str, Any]]:
    try:
        return await cached_json(f"binance_ticker_{pair}", 5, lambda: _binance_get("/api/v3/ticker/24hr", params={"symbol": pair.upper()}, timeout=12))
    except Exception as exc:
        logger.warning(f"Binance ticker failed for {pair}: {exc}")
        return None


_BINANCE_PAIR_RE = re.compile(r"^[A-Z0-9]{2,24}USDT$")


async def fetch_binance_tickers(pairs: List[str]) -> Dict[str, Dict[str, Any]]:
    unique_pairs = [pair for pair in dict.fromkeys(p.upper() for p in pairs if p) if _BINANCE_PAIR_RE.match(pair)]
    result: Dict[str, Dict[str, Any]] = {}
    for index in range(0, len(unique_pairs), 50):
        chunk = unique_pairs[index:index + 50]
        try:
            rows = await _binance_get("/api/v3/ticker/24hr", params={"symbols": json.dumps(chunk, separators=(",", ":"))}, timeout=20)
            for row in rows if isinstance(rows, list) else []:
                symbol = str(row.get("symbol", "")).upper()
                if symbol:
                    result[symbol] = row
        except Exception as exc:
            logger.warning(f"Binance ticker batch failed: {exc}")
    return result


def _binance_ticker_to_market(row: Dict[str, Any], base: str, name: str = "") -> Dict[str, Any]:
    return {
        "id": base.lower(),
        "symbol": base,
        "name": name or base,
        "current_price": float(row.get("lastPrice") or 0),
        "price_change_percentage_24h": float(row.get("priceChangePercent") or 0),
        "market_cap": None,
        "total_volume": float(row.get("quoteVolume") or 0),
        "high_24h": float(row.get("highPrice") or 0),
        "low_24h": float(row.get("lowPrice") or 0),
        "open_24h": float(row.get("openPrice") or 0),
        "prev_close_24h": float(row.get("prevClosePrice") or 0),
        "trade_count_24h": int(float(row.get("count") or 0)),
        "weighted_avg_price_24h": float(row.get("weightedAvgPrice") or 0),
        "source": "binance",
        "binance_pair": row.get("symbol"),
        "updated_at": datetime.fromtimestamp(int(row.get("closeTime") or 0) / 1000, tz=None).isoformat() if row.get("closeTime") else datetime.utcnow().isoformat(),
    }


async def fetch_coingecko_markets(limit: int = 100, page: int = 1) -> List[Dict[str, Any]]:
    limit = max(1, min(250, int(limit)))
    page = max(1, int(page))
    return await cached_json(
        f"coingecko_markets_{limit}_{page}",
        30,
        lambda: _fetch_json(
            f"{COINGECKO_BASE_URL}/coins/markets",
            params={
                "vs_currency": "usd",
                "order": "market_cap_desc",
                "per_page": limit,
                "page": page,
                "sparkline": "true",
                "price_change_percentage": "24h",
            },
            headers=_coingecko_headers(),
            timeout=30,
        ),
    )


def _paprika_money(value: Any) -> Optional[float]:
    if isinstance(value, dict):
        value = value.get("price")
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _paprika_ticker_to_market(item: Dict[str, Any]) -> Dict[str, Any]:
    quote = (item.get("quotes") or {}).get("USD") or {}
    symbol = str(item.get("symbol") or "").upper()
    supply = item.get("circulating_supply")
    max_supply = item.get("max_supply")
    return {
        "id": item.get("id"),
        "symbol": symbol,
        "name": item.get("name") or symbol,
        "image": None,
        "current_price": quote.get("price"),
        "price_change_percentage_24h": quote.get("percent_change_24h"),
        "market_cap": quote.get("market_cap"),
        "total_volume": quote.get("volume_24h"),
        "market_cap_rank": item.get("rank"),
        "high_24h": quote.get("high_24h"),
        "low_24h": quote.get("low_24h"),
        "circulating_supply": supply,
        "total_supply": item.get("total_supply"),
        "max_supply": max_supply,
        "ath": _paprika_money(quote.get("ath")),
        "atl": _paprika_money(quote.get("atl")),
        "sparkline_in_7d": None,
        "source": "coinpaprika",
        "updated_at": datetime.utcnow().isoformat(),
    }


async def fetch_paprika_markets(limit: int = 100) -> List[Dict[str, Any]]:
    limit = max(1, min(250, int(limit)))
    data = await cached_json(
        "paprika_markets",
        60,
        lambda: _fetch_json(f"{COINPAPRIKA_API_URL}/tickers", params={"quotes": "USD"}, timeout=30),
    )
    rows = data if isinstance(data, list) else []
    return [_paprika_ticker_to_market(item) for item in rows[:limit]]


async def fetch_cmc_markets(limit: int = 100) -> List[Dict[str, Any]]:
    limit = max(1, min(250, int(limit)))
    base = COINMARKETCAP_API_URL if COINMARKETCAP_API_KEY else COINMARKETCAP_KEYLESS_URL
    headers = {"X-CMC_PRO_API_KEY": COINMARKETCAP_API_KEY} if COINMARKETCAP_API_KEY else {}

    async def loader():
        data = await _fetch_json(
            f"{base}/v1/cryptocurrency/listings/latest",
            params={"start": 1, "limit": limit, "convert": "USD"},
            headers=headers,
            timeout=30,
        )
        payload = data.get("data") if isinstance(data, dict) else data
        if isinstance(payload, dict):
            payload = payload.get("coins") or payload.get("data") or []
        return payload if isinstance(payload, list) else []

    rows = await cached_json(f"cmc_markets_{limit}", 60, loader)
    markets = []
    for item in rows[:limit]:
        quote = ((item.get("quote") or {}).get("USD")) or {}
        symbol = str(item.get("symbol") or "").upper()
        markets.append({
            "id": item.get("slug") or item.get("id"),
            "symbol": symbol,
            "name": item.get("name") or symbol,
            "image": None,
            "current_price": quote.get("price"),
            "price_change_percentage_24h": quote.get("percent_change_24h"),
            "market_cap": quote.get("market_cap"),
            "total_volume": quote.get("volume_24h"),
            "market_cap_rank": item.get("cmc_rank") or item.get("rank"),
            "high_24h": None,
            "low_24h": None,
            "circulating_supply": item.get("circulating_supply"),
            "total_supply": item.get("total_supply"),
            "max_supply": item.get("max_supply"),
            "ath": None,
            "atl": None,
            "sparkline_in_7d": None,
            "source": "coinmarketcap",
            "updated_at": datetime.utcnow().isoformat(),
        })
    return markets


async def fetch_global_metrics() -> Dict[str, Any]:
    async def loader():
        data = await _fetch_json(f"{COINGECKO_BASE_URL}/global", headers=_coingecko_headers(), timeout=20)
        global_data = data.get("data", {})
        return {
            "total_market_cap_usd": (global_data.get("total_market_cap") or {}).get("usd"),
            "total_volume_24h_usd": (global_data.get("total_volume") or {}).get("usd"),
            "btc_dominance": (global_data.get("market_cap_percentage") or {}).get("btc"),
            "eth_dominance": (global_data.get("market_cap_percentage") or {}).get("eth"),
            "market_cap_change_24h": global_data.get("market_cap_change_percentage_24h_usd"),
            "active_cryptocurrencies": global_data.get("active_cryptocurrencies"),
        }
    try:
        return await cached_json("coingecko_global", 60, loader)
    except Exception as exc:
        logger.warning(f"Global metrics unavailable: {exc}")

    async def paprika_loader():
        data = await _fetch_json(f"{COINPAPRIKA_API_URL}/global", timeout=20)
        quote = (data.get("quotes") or {}).get("USD") or {}
        return {
            "total_market_cap_usd": quote.get("total_market_cap"),
            "total_volume_24h_usd": quote.get("volume_24h"),
            "btc_dominance": quote.get("btc_dominance"),
            "eth_dominance": quote.get("eth_dominance"),
            "market_cap_change_24h": quote.get("market_cap_change_24h"),
            "active_cryptocurrencies": data.get("active_cryptocurrencies"),
        }

    try:
        return await cached_json("paprika_global", 60, paprika_loader)
    except Exception as exc:
        logger.warning(f"Paprika global metrics unavailable: {exc}")

    async def cmc_loader():
        base = COINMARKETCAP_API_URL if COINMARKETCAP_API_KEY else COINMARKETCAP_KEYLESS_URL
        headers = {"X-CMC_PRO_API_KEY": COINMARKETCAP_API_KEY} if COINMARKETCAP_API_KEY else {}
        data = await _fetch_json(f"{base}/v1/global-metrics/quotes/latest", params={"convert": "USD"}, headers=headers, timeout=20)
        payload = data.get("data") if isinstance(data, dict) else {}
        quote = (payload.get("quote") or {}).get("USD") or {}
        return {
            "total_market_cap_usd": quote.get("total_market_cap"),
            "total_volume_24h_usd": quote.get("total_volume_24h"),
            "btc_dominance": payload.get("btc_dominance"),
            "eth_dominance": payload.get("eth_dominance"),
            "market_cap_change_24h": quote.get("total_market_cap_yesterday_percentage_change"),
            "active_cryptocurrencies": payload.get("active_cryptocurrencies"),
        }

    try:
        return await cached_json("cmc_global", 60, cmc_loader)
    except Exception as exc:
        logger.warning(f"CMC global metrics unavailable: {exc}")
        return {}


async def fetch_fear_greed() -> Dict[str, Any]:
    async def loader():
        data = await _fetch_json("https://api.alternative.me/fng/?limit=1&format=json", timeout=15)
        point = (data.get("data") or [{}])[0]
        return {
            "value": int(point.get("value")) if point.get("value") is not None else None,
            "classification": point.get("value_classification"),
            "source": "alternative.me",
            "updated_at": datetime.fromtimestamp(int(point.get("timestamp") or 0), tz=None).isoformat() if point.get("timestamp") else datetime.utcnow().isoformat(),
        }
    try:
        return await cached_json("fear_greed", 5 * 60, loader)
    except Exception as exc:
        logger.warning(f"Fear & Greed unavailable: {exc}")
        return {"value": None, "classification": None, "source": "alternative.me", "updated_at": datetime.utcnow().isoformat()}


async def _load_market_snapshot(limit: int = 100) -> Dict[str, Any]:
    listings: List[Dict[str, Any]] = []
    source = "coingecko"
    try:
        listings = await fetch_coingecko_markets(limit=limit, page=1)
    except Exception as exc:
        logger.warning(f"CoinGecko markets unavailable: {exc}")
        listings = []

    if not listings:
        for provider_name, provider_fetch in (("coinpaprika", fetch_paprika_markets), ("coinmarketcap", fetch_cmc_markets)):
            try:
                listings = await provider_fetch(limit=limit)
                if listings:
                    source = provider_name
                    break
            except Exception as exc:
                logger.warning(f"{provider_name} markets unavailable: {exc}")
        if not listings:
            source = "coingecko"

    if listings:
        pair_by_symbol: Dict[str, str] = {}
        symbol_by_pair: Dict[str, str] = {}
        for item in listings:
            symbol = str(item.get("symbol", "")).upper()
            pair = await binance_pair_for_symbol(symbol)
            if pair:
                pair_by_symbol[symbol] = pair
                symbol_by_pair[pair] = symbol
        tickers = await fetch_binance_tickers(list(pair_by_symbol.values())) if pair_by_symbol else {}
        merged = []
        for item in listings:
            symbol = str(item.get("symbol", "")).upper()
            pair = pair_by_symbol.get(symbol)
            ticker = tickers.get(pair) if pair else None
            if ticker:
                market = _binance_ticker_to_market(ticker, symbol, item.get("name") or symbol)
                market.update({
                    "id": item.get("id", market["id"]),
                    "name": item.get("name", market["name"]),
                    "market_cap": item.get("market_cap"),
                    "market_cap_rank": item.get("market_cap_rank"),
                    "circulating_supply": item.get("circulating_supply"),
                    "total_supply": item.get("total_supply"),
                    "max_supply": item.get("max_supply"),
                    "ath": (item.get("ath") or {}).get("usd") if isinstance(item.get("ath"), dict) else item.get("ath"),
                    "atl": (item.get("atl") or {}).get("usd") if isinstance(item.get("atl"), dict) else item.get("atl"),
                    "image": item.get("image"),
                    "sparkline_in_7d": item.get("sparkline_in_7d"),
                    "source": f"{source}+binance",
                })
                merged.append(market)
            else:
                merged.append({
                    "id": item.get("id"),
                    "symbol": symbol,
                    "name": item.get("name", symbol),
                    "image": item.get("image"),
                    "current_price": item.get("current_price"),
                    "price_change_percentage_24h": item.get("price_change_percentage_24h"),
                    "market_cap": item.get("market_cap"),
                    "total_volume": item.get("total_volume"),
                    "market_cap_rank": item.get("market_cap_rank"),
                    "high_24h": item.get("high_24h"),
                    "low_24h": item.get("low_24h"),
                    "circulating_supply": item.get("circulating_supply"),
                    "total_supply": item.get("total_supply"),
                    "max_supply": item.get("max_supply"),
                    "ath": (item.get("ath") or {}).get("usd") if isinstance(item.get("ath"), dict) else item.get("ath"),
                    "atl": (item.get("atl") or {}).get("usd") if isinstance(item.get("atl"), dict) else item.get("atl"),
                    "sparkline_in_7d": item.get("sparkline_in_7d"),
                    "source": source,
                    "updated_at": datetime.utcnow().isoformat(),
                })
        listings = merged
        source = f"{source}+binance"
    else:
        try:
            info = await fetch_binance_exchange_info()
            rows = await _binance_get("/api/v3/ticker/24hr", timeout=30)
            pair_to_base = info.get("pair_to_base", {})
            listings = []
            for row in rows if isinstance(rows, list) else []:
                pair = str(row.get("symbol", "")).upper()
                base = pair_to_base.get(pair)
                if not base:
                    continue
                market = _binance_ticker_to_market(row, base)
                market["market_cap_rank"] = None
                listings.append(market)
            listings.sort(key=lambda item: item.get("total_volume") or 0, reverse=True)
            listings = listings[:limit]
            source = "binance"
        except Exception as exc:
            logger.error(f"Binance market fallback failed: {exc}")
            listings = []

    return {
        "coins": listings,
        "global": await fetch_global_metrics(),
        "fear_greed": await fetch_fear_greed(),
        "source": source,
        "updated_at": datetime.utcnow().isoformat(),
        "stale": False,
    }


async def fetch_market_snapshot(limit: int = 100) -> Dict[str, Any]:
    return await cached_json(f"market_snapshot_{limit}", 20, lambda: _load_market_snapshot(limit))


async def get_coin_price(coin: str) -> Optional[Dict[str, Any]]:
    record = coins.find_coin_record(coin)
    symbol = _normalize_asset_symbol(str(record.get("symbol") if record else coin))
    name = str(record.get("name") if record else symbol)
    pair = await binance_pair_for_symbol(symbol)
    if pair:
        ticker = await fetch_binance_ticker(pair)
        if ticker:
            market = _binance_ticker_to_market(ticker, symbol, name)
            if record:
                market.update({"id": record.get("id"), "name": record.get("name", name), "symbol": symbol})
            return market
    coin_id = coins.find_coin(coin)
    if not coin_id:
        return None
    market_data = await fetch_market_data(coin_id)
    if not market_data:
        return None
    md = market_data.get("market_data", {})
    current = (md.get("current_price") or {}).get("usd")
    if current is None:
        return None
    return {
        "id": market_data.get("id", coin_id),
        "symbol": symbol,
        "name": market_data.get("name", name),
        "current_price": current,
        "price_change_percentage_24h": md.get("price_change_percentage_24h"),
        "market_cap": (md.get("market_cap") or {}).get("usd"),
        "total_volume": (md.get("total_volume") or {}).get("usd"),
        "high_24h": (md.get("high_24h") or {}).get("usd"),
        "low_24h": (md.get("low_24h") or {}).get("usd"),
        "source": "coingecko",
        "updated_at": datetime.utcnow().isoformat(),
    }


BINANCE_INTERVALS = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d", "3d", "1w", "1M"}


async def fetch_binance_klines(pair: str, interval: str = "1h", limit: int = 120) -> List[Dict[str, Any]]:
    interval = interval if interval in BINANCE_INTERVALS else "1h"
    limit = max(2, min(1000, int(limit)))
    rows = await _binance_get(
        "/api/v3/klines",
        params={"symbol": pair.upper(), "interval": interval, "limit": limit},
        timeout=20,
    )
    candles = []
    for row in rows if isinstance(rows, list) else []:
        candles.append({
            "time": int(row[0]) // 1000,
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
        })
    return candles


async def fetch_coin_history(coin: str, interval: str = "1h", limit: int = 120) -> Dict[str, Any]:
    interval = interval if interval in BINANCE_INTERVALS or interval in {"1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w", "1y"} else "1h"
    binance_interval = {"1y": "1M"}.get(interval, interval)
    limit = max(20, min(1000, int(limit)))
    key = f"history_{coin}_{interval}_{limit}"

    async def loader():
        record = coins.find_coin_record(coin)
        symbol = _normalize_asset_symbol(str(record.get("symbol") if record else coin))
        pair = await binance_pair_for_symbol(symbol)
        if pair:
            try:
                candles = await fetch_binance_klines(pair, binance_interval if binance_interval in BINANCE_INTERVALS else "1h", limit)
                if candles:
                    return {"candles": candles, "source": "binance", "symbol": symbol, "pair": pair, "interval": interval, "updated_at": datetime.utcnow().isoformat()}
            except Exception as exc:
                logger.warning(f"Binance history failed for {pair}: {exc}")
        coin_id = coins.find_coin(coin)
        if not coin_id:
            raise RuntimeError("Asset not found")
        days_map = {"1m": 30, "5m": 7, "15m": 7, "30m": 7, "1h": 7, "4h": 14, "1d": 30, "1w": 365, "1M": 365, "1y": 365}
        days = days_map.get(interval, 30 if interval == "1m" else 7)
        try:
            rows = await _fetch_json(
                f"{COINGECKO_BASE_URL}/coins/{coin_id}/ohlc",
                params={"vs_currency": "usd", "days": days},
                headers=_coingecko_headers(),
                timeout=30,
            )
            candles = [
                {"time": int(row[0]) // 1000, "open": float(row[1]), "high": float(row[2]), "low": float(row[3]), "close": float(row[4]), "volume": 0.0}
                for row in rows[-limit:]
            ]
            if candles:
                return {"candles": candles, "source": "coingecko", "symbol": symbol, "coin_id": coin_id, "interval": interval, "updated_at": datetime.utcnow().isoformat()}
        except Exception as exc:
            logger.warning(f"CoinGecko OHLC failed for {coin_id}: {exc}")
        chart = await _fetch_json(
            f"{COINGECKO_BASE_URL}/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": days},
            headers=_coingecko_headers(),
            timeout=30,
        )
        prices = chart.get("prices", [])[-limit:]
        volumes = chart.get("total_volumes", [])
        offset = len(chart.get("prices", [])) - len(prices)
        candles = []
        for index, item in enumerate(prices):
            price = float(item[1])
            volume = volumes[offset + index][1] if offset + index < len(volumes) else 0.0
            candles.append({"time": int(item[0]) // 1000, "open": price, "high": price, "low": price, "close": price, "volume": float(volume or 0)})
        return {"candles": candles, "source": "coingecko", "symbol": symbol, "coin_id": coin_id, "interval": interval, "updated_at": datetime.utcnow().isoformat()}

    return await cached_json(key, 120, loader)


async def fetch_binance_depth(pair: str, limit: int = 20) -> Dict[str, Any]:
    limit = max(5, min(100, int(limit)))
    return await _binance_get("/api/v3/depth", params={"symbol": pair.upper(), "limit": limit}, timeout=15)


async def fetch_market_overview() -> str:
    top_ids = ["bitcoin", "ethereum", "solana", "ripple", "cardano", "dogecoin", "polkadot", "avalanche-2", "chainlink", "polygon"]
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={','.join(top_ids)}&vs_currencies=usd&include_24hr_change=true&include_market_cap=true"
    headers = {}
    if COINGECKO_API_KEY:
        headers["x-cg-demo-api-key"] = COINGECKO_API_KEY

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                name_map = {
                    "bitcoin": "₿ BTC", "ethereum": "⟠ ETH", "solana": "◎ SOL",
                    "ripple": "✕ XRP", "cardano": "🅰 ADA", "dogecoin": "Ð DOGE",
                    "polkadot": "● DOT", "avalanche-2": "🔺 AVAX", "chainlink": "⬡ LINK",
                    "polygon": "⬡ MATIC",
                }
                lines = ["📊 **Market Overview**\n"]
                for cid in top_ids:
                    if cid in data:
                        d = data[cid]
                        price = d.get("usd", 0)
                        change = d.get("usd_24h_change", 0)
                        mcap = d.get("usd_market_cap", 0)
                        arrow = "🟢" if change >= 0 else "🔴"
                        name = name_map.get(cid, cid)
                        lines.append(f"{arrow} **{name}** — `${price:,.2f}`\n   _{change:+.2f}%_ | Cap: `${mcap:,.0f}`")
                return "\n\n".join(lines) + "\n\n💡 Type any coin name for signal!"
    except Exception as e:
        logger.error(f"Market overview error: {e}")

    return "⚠️ Market data temporarily unavailable. Try again later."


# ═══════════════════════════════════════════════════════════════════════════
# TECHNICAL ANALYSIS ENGINE
# ═══════════════════════════════════════════════════════════════════════════

class TechnicalAnalyzer:
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        if len(prices) < period + 1:
            return 50.0
        gains, losses = [], []
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            gains.append(max(0, change))
            losses.append(max(0, -change))
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1.0 + rs))

    @staticmethod
    def calculate_macd(prices: List[float]) -> str:
        if len(prices) < 26:
            return "NEUTRAL"
        k12, k26 = 2/(12+1), 2/(26+1)
        ema12 = sum(prices[:12])/12
        ema26 = sum(prices[:26])/26
        for p in prices[12:]:
            ema12 = p * k12 + ema12 * (1-k12)
        for p in prices[26:]:
            ema26 = p * k26 + ema26 * (1-k26)
        return "BULLISH" if ema12 > ema26 else "BEARISH" if ema12 < ema26 else "NEUTRAL"

    @staticmethod
    def analyze_volume(volumes: List[float]) -> str:
        if len(volumes) < 6:
            return "NEUTRAL"
        recent = sum(volumes[-3:]) / 3
        prev = sum(volumes[-6:-3]) / 3
        return "INCREASING" if recent > prev * 1.1 else "DECREASING" if recent < prev * 0.9 else "NEUTRAL"

    @staticmethod
    def analyze_bollinger(prices: List[float], period: int = 20) -> str:
        if len(prices) < period:
            return "MIDDLE"
        recent = prices[-1]
        sma = sum(prices[-period:]) / period
        variance = sum((p - sma)**2 for p in prices[-period:]) / period
        std = math.sqrt(variance)
        upper, lower = sma + 2*std, sma - 2*std
        if recent >= upper:
            return "UPPER"
        elif recent <= lower:
            return "LOWER"
        return "MIDDLE"

    @staticmethod
    def generate_technical_indicators(symbol: str, market_data: Dict) -> TechnicalIndicators:
        candles = market_data.get("candles") or market_data.get("history", {}).get("candles") or []
        prices: List[float] = []
        volumes: List[float] = []
        lows: List[float] = []
        highs: List[float] = []

        if candles and isinstance(candles[0], dict):
            prices = [float(c.get("close") or 0) for c in candles if float(c.get("close") or 0) > 0]
            volumes = [float(c.get("volume") or 0) for c in candles]
            lows = [float(c.get("low") or 0) for c in candles if float(c.get("low") or 0) > 0]
            highs = [float(c.get("high") or 0) for c in candles if float(c.get("high") or 0) > 0]
        else:
            try:
                chart = market_data.get("market_data", {}).get("sparkline_7d", {}).get("price", [])
                prices = [float(p) for p in chart if isinstance(p, (int, float)) and p > 0]
            except Exception:
                pass

        md = market_data.get("market_data", {})
        current_price = (
            market_data.get("current_price")
            or (market_data.get("binance") or {}).get("current_price")
            or (md.get("current_price") or {}).get("usd")
            or (prices[-1] if prices else 0)
        )
        current_price = float(current_price or 0)
        if current_price <= 0 and prices:
            current_price = prices[-1]

        high_24 = market_data.get("high_24h") or (md.get("high_24h") or {}).get("usd") or (max(highs[-20:]) if highs else current_price * 1.02)
        low_24 = market_data.get("low_24h") or (md.get("low_24h") or {}).get("usd") or (min(lows[-20:]) if lows else current_price * 0.98)
        support = min(lows[-20:]) if lows else float(low_24 or current_price * 0.95)
        resistance = max(highs[-20:]) if highs else float(high_24 or current_price * 1.05)
        if support <= 0:
            support = current_price * 0.95
        if resistance <= support:
            resistance = current_price * 1.05

        enough_history = len(prices) >= 30
        rsi = TechnicalAnalyzer.calculate_rsi(prices) if enough_history else 50.0
        macd = TechnicalAnalyzer.calculate_macd(prices) if enough_history else "NEUTRAL"
        vol_trend = TechnicalAnalyzer.analyze_volume(volumes) if len(volumes) >= 6 else "NEUTRAL"
        bb_pos = TechnicalAnalyzer.analyze_bollinger(prices) if enough_history else "MIDDLE"

        trend_score = 0
        if rsi < 30: trend_score += 2
        elif rsi > 70: trend_score -= 2
        if macd == "BULLISH": trend_score += 1
        elif macd == "BEARISH": trend_score -= 1
        if vol_trend == "INCREASING": trend_score += 1
        elif vol_trend == "DECREASING": trend_score -= 1
        if bb_pos == "LOWER": trend_score += 1
        elif bb_pos == "UPPER": trend_score -= 1
        confidence = max(20, min(90, 50 + trend_score * 7)) if enough_history else 45.0
        risk_reward = round((resistance - current_price) / max(current_price - support, current_price * 0.001), 2) if current_price > 0 else 0.0

        return TechnicalIndicators(
            rsi=round(rsi, 1),
            macd=macd,
            volume_trend=vol_trend,
            bb_position=bb_pos,
            support_level=f"${support:,.2f}" if support else "—",
            resistance_level=f"${resistance:,.2f}" if resistance else "—",
            stop_loss=f"${support:,.2f}" if support else "—",
            risk_reward_ratio=risk_reward,
            confidence_score=round(confidence, 1),
        )


# ═══════════════════════════════════════════════════════════════════════════
# AI SIGNAL GENERATOR
# ═══════════════════════════════════════════════════════════════════════════

class AISignalGenerator:
    def __init__(self):
        self._stats = {"ai_success": 0, "ai_fail": 0, "fallback": 0}

    async def _call_openrouter(self, system: str, user_msg: str) -> Optional[str]:
        if not OPENROUTER_API_KEY:
            return None
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://t.me/hextrades_bot",
                    },
                    json={
                        "model": AI_MODEL,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": user_msg},
                        ],
                        "temperature": AI_TEMPERATURE,
                        "max_tokens": AI_MAX_TOKENS,
                    },
                )
                if resp.status_code == 200:
                    content = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                    if content:
                        return content
        except Exception as e:
            logger.warning(f"OpenRouter API error: {e}")
        return None

    async def generate_signal_report(self, symbol: str, market_data: dict) -> str:
        system = """You are HEX TRADES AI, a professional crypto trading analyst.

Generate a complete trading signal report with this EXACT format. Be direct and data-driven.

OUTPUT FORMAT:
🎯 **SIGNAL: [BUY/SELL/HOLD]**
📈 **Trend: [BULLISH/BEARISH/NEUTRAL]**

─── MARKET DATA ───
💵 Current Price: $XX,XXX.XX
📊 24h Change: +X.XX%
🏦 Market Cap: $X.XXB

─── TECHNICAL INDICATORS ───
📊 **RSI (14):** XX.X
📊 **MACD:** [BULLISH/BEARISH/NEUTRAL]
📊 **Volume:** [INCREASING/DECREASING/NEUTRAL]
📊 **Bollinger Bands:** [Upper/Middle/Lower]

─── TRADE SETUP ───
⚡ Entry Zone: $XX,XXX - $XX,XXX
🎯 Target 1: $XX,XXX
🎯 Target 2: $XX,XXX
🎯 Target 3: $XX,XXX
🛑 Stop-Loss: $XX,XXX
📊 R:R Ratio: 1:X.XX

─── RISK ASSESSMENT ───
⚠️ Risk Level: [LOW/MEDIUM/HIGH]
💪 Confidence Score: XX%

─── SIGNAL EXPLANATION ───
[2-3 sentences explaining the signal reasoning]

─── EXECUTION PLAN ───
✅ [Step 1]
✅ [Step 2]
✅ [Step 3]

─── KEY LEVELS ───
🟢 Support: $XX,XXX
🔴 Resistance: $XX,XXX

⚠️ Not financial advice. Always DYOR.

© CRYPTO PLUS — Developed by Eren"""

        indicators = TechnicalAnalyzer.generate_technical_indicators(symbol, market_data)
        md = market_data.get("market_data", {})
        context = {
            "symbol": symbol.upper(),
            "current_price": market_data.get("current_price") or (md.get("current_price") or {}).get("usd"),
            "price_change_24h": market_data.get("price_change_percentage_24h") or md.get("price_change_percentage_24h"),
            "market_cap": market_data.get("market_cap") or (md.get("market_cap") or {}).get("usd"),
            "total_volume_24h": market_data.get("total_volume") or (md.get("total_volume") or {}).get("usd"),
            "high_24h": market_data.get("high_24h") or (md.get("high_24h") or {}).get("usd"),
            "low_24h": market_data.get("low_24h") or (md.get("low_24h") or {}).get("usd"),
            "history_source": market_data.get("history_source"),
            "history_interval": market_data.get("history_interval"),
            "technical_indicators": {
                "rsi": indicators.rsi,
                "macd": indicators.macd,
                "volume_trend": indicators.volume_trend,
                "bollinger_position": indicators.bb_position,
                "support": indicators.support_level,
                "resistance": indicators.resistance_level,
                "stop_loss": indicators.stop_loss,
                "risk_reward_ratio": indicators.risk_reward_ratio,
                "confidence_score": indicators.confidence_score,
            },
            "prediction": market_data.get("prediction"),
        }
        user_msg = (
            f"Generate a trading signal for {symbol.upper()}. "
            "Use only the verified market data below; if a value is null or unavailable, say unavailable instead of inventing it.\n"
            f"VERIFIED DATA: {json.dumps(context, default=str)}"
        )
        result = await self._call_openrouter(system, user_msg)
        if result:
            self._stats["ai_success"] += 1
            return result

        self._stats["ai_fail"] += 1
        return await self._generate_fallback_signal(symbol, market_data)

    async def _generate_fallback_signal(self, symbol: str, market_data: dict) -> str:
        self._stats["fallback"] += 1

        md = market_data.get("market_data", {})
        candles = market_data.get("candles") or market_data.get("history", {}).get("candles") or []
        last_close = float(candles[-1].get("close") or 0) if candles and isinstance(candles[-1], dict) else 0
        price = float(
            market_data.get("current_price")
            or (market_data.get("binance") or {}).get("current_price")
            or (md.get("current_price") or {}).get("usd")
            or last_close
            or 0
        )
        if price <= 0:
            return (
                "🎯 **SIGNAL: HOLD**\n\n"
                "─── MARKET DATA ───\n"
                "⚠️ Live market data is temporarily unavailable for this asset.\n\n"
                "Try again shortly or use `/market` for currently indexed coins.\n\n"
                "⚠️ Not financial advice. Always DYOR."
            )
        change_24h = float(market_data.get("price_change_percentage_24h") or md.get("price_change_percentage_24h") or 0)
        mcap = float(market_data.get("market_cap") or (md.get("market_cap") or {}).get("usd") or 0)
        high_24 = float(market_data.get("high_24h") or (md.get("high_24h") or {}).get("usd") or max([c.get("high", price) for c in candles[-20:] if isinstance(c, dict)] or [price * 1.02]))
        low_24 = float(market_data.get("low_24h") or (md.get("low_24h") or {}).get("usd") or min([c.get("low", price) for c in candles[-20:] if isinstance(c, dict)] or [price * 0.98]))

        indicators = TechnicalAnalyzer.generate_technical_indicators(symbol, market_data)

        # Determine signal
        score = 0
        if indicators.rsi < 30: score += 2
        elif indicators.rsi > 70: score -= 2
        if indicators.macd == "BULLISH": score += 1
        elif indicators.macd == "BEARISH": score -= 1
        if indicators.volume_trend == "INCREASING": score += 1
        elif indicators.volume_trend == "DECREASING": score -= 1
        if indicators.bb_position == "LOWER": score += 1
        elif indicators.bb_position == "UPPER": score -= 1

        if score >= 3:
            signal, trend = Signal.BUY, TrendDirection.STRONGLY_BULLISH
        elif score >= 1:
            signal, trend = Signal.BUY, TrendDirection.BULLISH
        elif score <= -3:
            signal, trend = Signal.SELL, TrendDirection.STRONGLY_BEARISH
        elif score <= -1:
            signal, trend = Signal.SELL, TrendDirection.BEARISH
        else:
            signal, trend = Signal.HOLD, TrendDirection.NEUTRAL

        # Build explanation
        signal_lines = []
        if signal == Signal.BUY:
            if indicators.rsi < 35: signal_lines.append("RSI in oversold territory suggesting a bounce")
            if indicators.macd == "BULLISH": signal_lines.append("MACD showing bullish momentum")
            if indicators.bb_position == "LOWER": signal_lines.append("Price at lower Bollinger Band indicating potential reversal")
        elif signal == Signal.SELL:
            if indicators.rsi > 65: signal_lines.append("RSI in overbought territory suggesting pullback")
            if indicators.macd == "BEARISH": signal_lines.append("MACD showing bearish momentum")
            if indicators.bb_position == "UPPER": signal_lines.append("Price at upper Bollinger Band indicating potential reversal")
        else:
            signal_lines.append("Mixed signals across indicators — waiting for clearer direction")
        explanation = " ".join(signal_lines) if signal_lines else "Technical analysis indicates current market conditions favor this position."

        # Build execution plan
        if signal == Signal.BUY:
            plan = (
                f"✅ Enter 40% position at ${price:,.2f}\n"
                f"✅ Add 30% if price holds\n"
                f"✅ Set stop-loss at ${price*0.93:,.2f}\n"
                f"✅ Take 50% profit at ${price*1.05:,.2f}\n"
                f"✅ Trail remaining to ${price*1.12:,.2f}"
            )
        elif signal == Signal.SELL:
            plan = (
                f"✅ Sell 40% position at ${price:,.2f}\n"
                f"✅ Set stop-loss at ${price*1.07:,.2f}\n"
                f"✅ Take profit at ${price*0.95:,.2f}"
            )
        else:
            plan = (
                f"✅ Wait for clear signal confirmation\n"
                f"✅ Monitor key levels: Support ${price*0.95:,.2f}, Resistance ${price*1.05:,.2f}\n"
                f"✅ Set alert for breakout"
            )

        risk = "HIGH" if abs(indicators.rsi - 50) > 20 else "MEDIUM"

        return (
            f"🎯 **SIGNAL: {signal.value}** {signal.arrow}\n"
            f"📈 **Trend:** {trend.value}\n\n"
            f"─── MARKET DATA ───\n"
            f"💵 **Price:** ${price:,.2f}\n"
            f"📊 **24h Change:** {change_24h:+.2f}%\n"
            f"🏦 **Market Cap:** ${mcap:,.0f}\n"
            f"📈 **24h High:** ${high_24:,.2f}\n"
            f"📉 **24h Low:** ${low_24:,.2f}\n\n"
            f"{indicators.summary()}\n\n"
            f"─── SIGNAL EXPLANATION ───\n"
            f"{explanation}\n\n"
            f"─── EXECUTION PLAN ───\n"
            f"{plan}\n\n"
            f"─── RISK ───\n"
            f"⚠️ Risk Level: {risk}\n"
            f"💪 Confidence: {indicators.confidence_score:.0f}%\n\n"
            f"⚠️ **Not financial advice.** Always DYOR.\n\n"
            f" **Report:** `/report {symbol}`\n\n"
            f"© CRYPTO PLUS — Developed by Eren"
        )


ai_gen = AISignalGenerator()


# ═══════════════════════════════════════════════════════════════════════════
# MINI APP REGISTRATION SYNC
# ═══════════════════════════════════════════════════════════════════════════

async def register_user_in_minapp(user) -> None:
    """Mirror bot registration into the CryptoPulse Mini App backend."""
    url = os.getenv("CRYPTOPULSE_API_URL", "")
    secret = os.getenv("INTERNAL_API_SECRET", "")
    if not url or not secret:
        return
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(
                f"{url}/api/users/register",
                headers={"X-Internal-Secret": secret},
                json={
                    "chat_id": user.id,
                    "username": user.username or "",
                    "first_name": user.first_name or "",
                    "source": "bot",
                },
            )
    except Exception as exc:
        logger.debug(f"Mini App registration skipped for user {user.id}: {exc}")


# ═══════════════════════════════════════════════════════════════════════════
# START HANDLER
# ═══════════════════════════════════════════════════════════════════════════

async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db.get_or_create_user(user.id, user.username or "", user.first_name or "")
    asyncio.create_task(register_user_in_minapp(user))

    _, used, limit, _ = db.check_signal_limit(user.id)

    text = (
        f"🚀 **CRYPTO PLUS v1.0**\n\n"
        f"👤 {md_escape(user.first_name or 'Trader')}\n"
        f"📈 Signals: {used}/{limit} today\n\n"
        f"💡 **Just type a coin name!** (e.g., `BTC`, `ETH`, `SOL`)\n"
        f"📋 `/report BTC` for full professional report\n\n"
        f"🆓 **Everything is completely free**\n"
        f"Developed by @Erenvk18"
    )

    # Add Mini App button if URL is configured
    if MINI_APP_URL:
        keyboard = [
            [InlineKeyboardButton("📱 Open Mini App", url=MINI_APP_URL)],
            [InlineKeyboardButton("💰 Top Coins", callback_data="top_coins"),
             InlineKeyboardButton("📊 Market", callback_data="market_overview")],
            [InlineKeyboardButton("🔮 Predict", callback_data="predict_menu"),
             InlineKeyboardButton("🔬 Analyze", callback_data="analyze_menu")],
            [InlineKeyboardButton("📊 My Stats", callback_data="my_stats"),
             InlineKeyboardButton("📋 Full Report", callback_data="report_example")],
            [InlineKeyboardButton("💼 Portfolio", callback_data="portfolio_menu"),
             InlineKeyboardButton("🔔 Alerts", callback_data="alerts_menu")],
            [InlineKeyboardButton("⚡ Auto Signals", callback_data="auto_signal_menu"),
             InlineKeyboardButton("❓ Help", callback_data="help_menu")],
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("💰 Top Coins", callback_data="top_coins"),
             InlineKeyboardButton("📊 Market", callback_data="market_overview")],
            [InlineKeyboardButton("🔮 Predict", callback_data="predict_menu"),
             InlineKeyboardButton("🔬 Analyze", callback_data="analyze_menu")],
            [InlineKeyboardButton("📊 My Stats", callback_data="my_stats"),
             InlineKeyboardButton("📋 Full Report", callback_data="report_example")],
            [InlineKeyboardButton("💼 Portfolio", callback_data="portfolio_menu"),
             InlineKeyboardButton("🔔 Alerts", callback_data="alerts_menu")],
            [InlineKeyboardButton("⚡ Auto Signals", callback_data="auto_signal_menu"),
             InlineKeyboardButton("❓ Help", callback_data="help_menu")],
        ]

    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))


# ═══════════════════════════════════════════════════════════════════════════
# SIGNAL COMMAND HANDLER
# ═══════════════════════════════════════════════════════════════════════════

async def signal_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.message.reply_text(
            "📊 **Usage:** `/signal BTC` or just type a coin name!\n\n"
            "Examples: `/signal ETH`, `/signal SOL`, `/signal DOGE`",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    symbol = clean_symbol(context.args[0])
    await _process_signal(update, context, symbol)


async def report_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.message.reply_text(
            "📋 **Usage:** `/report BTC`\n\n"
            "Get a full professional report with:\n"
            "• BUY/SELL/HOLD signal\n"
            "• Technical indicators (RSI, MACD, Volume, BB)\n"
            "• Trade setup with entry, targets, stop-loss\n"
            "• Risk assessment & confidence score\n"
            "• Execution plan",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    symbol = clean_symbol(context.args[0])
    await _process_signal(update, context, symbol)


async def _process_signal(update: Update, context: ContextTypes.DEFAULT_TYPE, symbol: str) -> None:
    user = update.effective_user
    db.get_or_create_user(user.id, user.username or "", user.first_name or "")
    db.increment_coin_request(symbol)

    allowed, used, limit, remaining = db.check_signal_limit(user.id)
    if not allowed:
        await update.message.reply_text(
            f"⚠️ **Daily signal limit reached!**\n\n"
            f"You've used {used}/{limit} signals today.\n"
            f"All HEX TRADES features are completely free, so please try again tomorrow.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    coin_id = coins.find_coin(symbol)
    if not coin_id:
        await update.message.reply_text(
            f"❌ Coin `{symbol}` not found.\n\n"
            f"Try a different name or check spelling.\n"
            f"`/top` for popular coins.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    await update.message.chat.send_action(action="typing")

    market_data = await fetch_market_data(coin_id) or {}
    try:
        history = await fetch_coin_history(symbol, "1h", 120)
        market_data["candles"] = history.get("candles", [])
        market_data["history_source"] = history.get("source")
        market_data["history_interval"] = history.get("interval")
        market_data["history_updated_at"] = history.get("updated_at")
    except Exception as exc:
        logger.warning(f"History unavailable for signal {symbol}: {exc}")
    try:
        ticker = await get_coin_price(symbol)
        if ticker:
            market_data["current_price"] = ticker.get("current_price")
            market_data["price_change_percentage_24h"] = ticker.get("price_change_percentage_24h")
            market_data["market_cap"] = ticker.get("market_cap")
            market_data["total_volume"] = ticker.get("total_volume")
            market_data["high_24h"] = ticker.get("high_24h")
            market_data["low_24h"] = ticker.get("low_24h")
            market_data["binance"] = ticker
    except Exception as exc:
        logger.warning(f"Ticker unavailable for signal {symbol}: {exc}")
    report = await ai_gen.generate_signal_report(symbol, market_data)
    db.increment_signal_usage(user.id)

    await update.message.reply_text(report, parse_mode=ParseMode.MARKDOWN)


# ═══════════════════════════════════════════════════════════════════════════
# MESSAGE HANDLER — Text = coin name → signal
# ═══════════════════════════════════════════════════════════════════════════

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle text messages — treat as coin name for signal."""
    user = update.effective_user
    text = update.message.text.strip()
    db.get_or_create_user(user.id, user.username or "", user.first_name or "")

    symbol = clean_symbol(text)
    await _process_signal(update, context, symbol)


# ═══════════════════════════════════════════════════════════════════════════
# PHOTO HANDLER — Not used (chart analysis removed)
# ═══════════════════════════════════════════════════════════════════════════

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Photos are not supported — tell user to type a coin name."""
    await update.message.reply_text(
        "📸 **Photo received but chart analysis is not available.**\n\n"
        "Please type a **coin name** for a trading signal!\n"
        "Example: `BTC`, `ETH`, `SOL`\n\n"
        "📋 `/report BTC` for full professional report",
        parse_mode=ParseMode.MARKDOWN,
    )


# ═══════════════════════════════════════════════════════════════════════════
# MARKET HANDLER
# ═══════════════════════════════════════════════════════════════════════════

async def market_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("📊 **Market Overview**\n\nFetching top coins...", parse_mode=ParseMode.MARKDOWN)
    text = await fetch_market_overview()
    keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data="market_overview"), InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))


# ═══════════════════════════════════════════════════════════════════════════
# STATS HANDLER
# ═══════════════════════════════════════════════════════════════════════════

async def stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db.get_or_create_user(user.id, user.username or "", user.first_name or "")
    user_data = db.get_or_create_user(user.id)
    total_signals = user_data.get("total_signals", 0)

    _, used, limit, remaining = db.check_signal_limit(user.id)
    portfolio = db.get_portfolio(user.id)
    invested = sum(p["amount"] * p["buy_price"] for p in portfolio)
    alerts = len(db.get_alerts(user.id))

    text = (
        f"📊 **Your Trading Dashboard**\n\n"
        f"👤 {md_escape(user.first_name or 'Trader')}\n"
        f"🆓 **Plan:** Free\n\n"
        f"📈 **Signals:** {used}/{limit} today ({remaining} remaining)\n"
        f"📊 **All-Time Signals:** {total_signals:,}\n"
        f"💼 **Portfolio Value:** ${invested:,.2f}\n"
        f"🔔 **Active Alerts:** {alerts}\n\n"
        f"💡 `/report BTC` for full analysis"
    )
    keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))


# ═══════════════════════════════════════════════════════════════════════════
# TOP COINS HANDLER
# ═══════════════════════════════════════════════════════════════════════════

async def top_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = "💰 **Top Coins**\n\nType any name for a signal!\n\n"
    top_list = [
        ("₿", "BTC", "Bitcoin"), ("⟠", "ETH", "Ethereum"), ("◎", "SOL", "Solana"),
        ("✕", "XRP", "XRP"), ("🅰", "ADA", "Cardano"), ("Ð", "DOGE", "Dogecoin"),
        ("●", "DOT", "Polkadot"), ("🔺", "AVAX", "Avalanche"), ("⬡", "LINK", "Chainlink"),
        ("⬡", "MATIC", "Polygon"), ("🔷", "DASH", "Dash"), ("💎", "XMR", "Monero"),
        ("🌐", "ATOM", "Cosmos"), ("⚡", "LTC", "Litecoin"), ("🦊", "BCH", "Bitcoin Cash"),
        ("🧩", "UNI", "Uniswap"), ("🌀", "TRX", "Tron"), ("🎮", "SAND", "The Sandbox"),
        ("👑", "SHIB", "Shiba Inu"), ("🌿", "ALGO", "Algorand"),
    ]
    for emoji, sym, name in top_list:
        text += f"{emoji} **{sym}** — {name}\n"
    text += f"\n💡 Just type a coin name!\n📋 `/report BTC` for full report"
    keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))


# ═══════════════════════════════════════════════════════════════════════════
# HELP HANDLER
# ═══════════════════════════════════════════════════════════════════════════

async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        f"❓ **CRYPTO PLUS v1.0 — Help**\n\n"
        f"📊 **Get a Signal:**\n"
        f"  → Just type a coin name: `BTC`, `ETH`, `SOL`\n"
        f"  → Or use: `/signal BTC`\n\n"
        f"📋 **Full Report:**\n"
        f"  → `/report ETH` — Complete analysis with indicators\n\n"
        f"🔮 **Price Prediction:**\n"
        f"  → `/predict BTC` — AI-powered price predictions\n\n"
        f"🔬 **Deep Analysis:**\n"
        f"  → `/analyze ETH` — Advanced technical analysis\n\n"
        f"🏆 **Market:**\n"
        f"  → `/market` — Top coins overview\n"
        f"  → `/top` — Popular coins list\n\n"
        f"💼 **Portfolio:**\n"
        f"  → `/add BTC 0.5 45000` — Add to portfolio\n"
        f"  → `/portfolio` — View portfolio\n"
        f"  → `/remove 1` — Remove item by ID\n\n"
        f"🔔 **Alerts:**\n"
        f"  → `/alert BTC 70000` — Alert when above $70K\n"
        f"  → `/alerts` — View alerts\n"
        f"  → `/removealert 1` — Remove alert\n\n"
        f"🆓 **All features are free:**\n"
        f"  → No premium plan\n"
        f"  → No payment needed\n\n"
        f"📊 **Stats:**\n"
        f"  → `/stats` — Your usage dashboard\n\n"
        f"📱 **Mini App:**\n"
        f"  → Click the button in the menu to open the Mini App"
    )
    keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))


# ═══════════════════════════════════════════════════════════════════════════
# PREMIUM HANDLER
# ═══════════════════════════════════════════════════════════════════════════

async def premium_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "🆓 **CRYPTO PLUS is completely free**\n\n"
        "All features are available without any premium plan or payment.\n"
        "Just use `/signal BTC`, `/report BTC`, `/predict BTC`, `/analyze ETH`, `/market`, `/portfolio`, or `/alerts`."
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


# ═══════════════════════════════════════════════════════════════════════════
# PORTFOLIO HANDLERS
# ═══════════════════════════════════════════════════════════════════════════

async def portfolio_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db.get_or_create_user(user.id)
    portfolio = db.get_portfolio(user.id)

    if not portfolio:
        await update.message.reply_text(
            "📭 **Portfolio is empty.**\n\n"
            "Add your first investment:\n"
            "`/add BTC 0.5 45000`\n"
            "`/add ETH 2 2800 swing trade`",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    lines = ["💼 **Your Portfolio**\n"]
    total_invested = 0
    total_current = 0

    for i, item in enumerate(portfolio, 1):
        coin = item["coin"]
        amount = item["amount"]
        buy_price = item["buy_price"]
        invested = amount * buy_price
        total_invested += invested

        current_price_data = await fetch_price(coin)
        current_price = current_price_data if isinstance(current_price_data, (int, float)) else 0
        current_value = amount * current_price
        total_current += current_value

        pnl = current_value - invested
        pnl_pct = (pnl / invested * 100) if invested else 0
        pnl_emoji = "🟢" if pnl >= 0 else "🔴"

        lines.append(
            f"{i}. **{coin}**\n"
            f"   Amount: `{amount:.4f}`\n"
            f"   Entry: `${buy_price:,.2f}` | Current: `${current_price:,.2f}`\n"
            f"   {pnl_emoji} P&L: `${pnl:+,.2f}` ({pnl_pct:+.2f}%)\n"
        )

    total_pnl = total_current - total_invested
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested else 0
    pnl_emoji = "🟢" if total_pnl >= 0 else "🔴"

    lines.append(
        f"─── SUMMARY ───\n"
        f"💵 Invested: `${total_invested:,.2f}`\n"
        f"💰 Current: `${total_current:,.2f}`\n"
        f"{pnl_emoji} Total P&L: `${total_pnl:+,.2f}` ({total_pnl_pct:+.2f}%)\n\n"
        f"➕ `/add` to add more\n"
        f"🗑️ `/remove 1` to remove"
    )

    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def portfolio_add_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db.get_or_create_user(user.id)

    if len(context.args) < 3:
        await update.message.reply_text(
            "📝 **Usage:** `/add <coin> <amount> <price> [notes]`\n\n"
            "Examples:\n"
            "`/add BTC 0.5 45000`\n"
            "`/add ETH 2 2800 swing trade`\n"
            "`/add SOL 10 140`",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    coin = clean_symbol(context.args[0])
    try:
        amount = float(context.args[1])
        buy_price = float(context.args[2])
    except ValueError:
        await update.message.reply_text("❌ Invalid amount or price. Use numbers.", parse_mode=ParseMode.MARKDOWN)
        return

    notes = " ".join(context.args[3:]) if len(context.args) > 3 else ""
    db.add_portfolio_item(user.id, coin, amount, buy_price, notes)
    invested = amount * buy_price

    await update.message.reply_text(
        f"✅ **Added to Portfolio!**\n\n"
        f"🪙 **{coin}** — `{amount:.4f}` units\n"
        f"💵 Entry: `${buy_price:,.2f}`\n"
        f"💸 Invested: `${invested:,.2f}`\n\n"
        f"📊 `/portfolio` to view all",
        parse_mode=ParseMode.MARKDOWN,
    )


async def portfolio_remove_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not context.args:
        await update.message.reply_text("Usage: `/remove <id>` — Use `/portfolio` to see IDs.", parse_mode=ParseMode.MARKDOWN)
        return
    try:
        item_id = int(context.args[0])
        if db.delete_portfolio_item(item_id, user.id):
            await update.message.reply_text(f"✅ Removed item #{item_id} from portfolio.", parse_mode=ParseMode.MARKDOWN)
        else:
            await update.message.reply_text(f"❌ Item #{item_id} not found.", parse_mode=ParseMode.MARKDOWN)
    except ValueError:
        await update.message.reply_text("❌ Invalid ID. Use a number.", parse_mode=ParseMode.MARKDOWN)


# ═══════════════════════════════════════════════════════════════════════════
# ALERT HANDLERS
# ═══════════════════════════════════════════════════════════════════════════

async def alert_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db.get_or_create_user(user.id)

    if len(context.args) < 2:
        await update.message.reply_text(
            "🔔 **Usage:** `/alert <coin> <price> [above/below]`\n\n"
            "Examples:\n"
            "`/alert BTC 70000` (alert when above $70K)\n"
            "`/alert ETH 2500 below` (alert when below)\n"
            "`/alert SOL 150`\n\n"
            "📋 `/alerts` to view all\n"
            "🗑️ `/removealert 1` to remove",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    coin = clean_symbol(context.args[0])
    try:
        price = float(context.args[1])
    except ValueError:
        await update.message.reply_text("❌ Invalid price. Use a number.", parse_mode=ParseMode.MARKDOWN)
        return

    direction = "below" if len(context.args) > 2 and context.args[2].lower() == "below" else "above"

    alert_id = db.add_alert(user.id, coin, price, direction)
    direction_word = "**above**" if direction == "above" else "**below**"
    await update.message.reply_text(
        f"✅ **Alert Set!** 🔔\n\n"
        f"🪙 {coin}\n"
        f"🎯 ${price:,.2f} ({direction_word})\n"
        f"🆔 Alert #{alert_id}\n\n"
        f"📋 `/alerts` to view all",
        parse_mode=ParseMode.MARKDOWN,
    )


async def alerts_list_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    alerts = db.get_alerts(user.id)

    if not alerts:
        await update.message.reply_text(
            "🔔 **No active alerts.**\n\n"
            "Set one: `/alert BTC 70000`",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    lines = ["🔔 **Your Alerts**\n"]
    for a in alerts:
        dir_symbol = "🔺" if a["direction"] == "above" else "🔻"
        dir_word = "above" if a["direction"] == "above" else "below"
        lines.append(f"{dir_symbol} #{a['id']} **{a['coin']}** — `${a['target_price']:,.2f}` ({dir_word})")

    lines.append(f"\n🗑️ `/removealert <id>` to remove")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def alert_remove_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not context.args:
        await update.message.reply_text("Usage: `/removealert <id>`", parse_mode=ParseMode.MARKDOWN)
        return
    try:
        alert_id = int(context.args[0])
        if db.remove_alert(alert_id, user.id):
            await update.message.reply_text(f"✅ Alert #{alert_id} removed.", parse_mode=ParseMode.MARKDOWN)
        else:
            await update.message.reply_text(f"❌ Alert #{alert_id} not found.", parse_mode=ParseMode.MARKDOWN)
    except ValueError:
        await update.message.reply_text("❌ Invalid ID.", parse_mode=ParseMode.MARKDOWN)


# ═══════════════════════════════════════════════════════════════════════════
# CALLBACK HANDLER — All menu buttons
# ═══════════════════════════════════════════════════════════════════════════

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    user = update.effective_user
    data = query.data

    # ─── START MENU ─────────────────────────────────────────────────────
    if data == "start_menu":
        db.get_or_create_user(user.id, user.username or "", user.first_name or "")
        asyncio.create_task(register_user_in_minapp(user))
        _, used, limit, _ = db.check_signal_limit(user.id)
        text = (
            f"🚀 **CRYPTO PLUS v1.0**\n\n"
            f"👤 {md_escape(user.first_name or 'Trader')}\n"
            f"📈 Signals: {used}/{limit} today\n\n"
            f"💡 **Just type a coin name!**\n"
            f"📋 `/report BTC` for full analysis"
        )
        
        # Add Mini App button if URL is configured
        if MINI_APP_URL:
            keyboard = [
                [InlineKeyboardButton("📱 Open Mini App", url=MINI_APP_URL)],
                [InlineKeyboardButton("💰 Top Coins", callback_data="top_coins"),
                 InlineKeyboardButton("📊 Market", callback_data="market_overview")],
                [InlineKeyboardButton("🔮 Predict", callback_data="predict_menu"),
                 InlineKeyboardButton("🔬 Analyze", callback_data="analyze_menu")],
                [InlineKeyboardButton("📊 My Stats", callback_data="my_stats"),
                 InlineKeyboardButton("📋 Full Report", callback_data="report_example")],
                [InlineKeyboardButton("💼 Portfolio", callback_data="portfolio_menu"),
                 InlineKeyboardButton("🔔 Alerts", callback_data="alerts_menu")],
                [InlineKeyboardButton("⚡ Auto Signals", callback_data="auto_signal_menu"),
                 InlineKeyboardButton("❓ Help", callback_data="help_menu")],
            ]
        else:
            keyboard = [
                [InlineKeyboardButton("💰 Top Coins", callback_data="top_coins"),
                 InlineKeyboardButton("📊 Market", callback_data="market_overview")],
                [InlineKeyboardButton("🔮 Predict", callback_data="predict_menu"),
                 InlineKeyboardButton("🔬 Analyze", callback_data="analyze_menu")],
                [InlineKeyboardButton("📊 My Stats", callback_data="my_stats"),
                 InlineKeyboardButton("📋 Full Report", callback_data="report_example")],
                [InlineKeyboardButton("💼 Portfolio", callback_data="portfolio_menu"),
                 InlineKeyboardButton("🔔 Alerts", callback_data="alerts_menu")],
                [InlineKeyboardButton("⚡ Auto Signals", callback_data="auto_signal_menu"),
                 InlineKeyboardButton("❓ Help", callback_data="help_menu")],
            ]
        
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── TOP COINS ──────────────────────────────────────────────────────
    if data == "top_coins":
        text = "💰 **Top Coins**\n\nType any name for a signal!\n\n"
        top_list = [
            ("₿", "BTC", "Bitcoin"), ("⟠", "ETH", "Ethereum"), ("◎", "SOL", "Solana"),
            ("✕", "XRP", "XRP"), ("🅰", "ADA", "Cardano"), ("Ð", "DOGE", "Dogecoin"),
            ("●", "DOT", "Polkadot"), ("🔺", "AVAX", "Avalanche"), ("⬡", "LINK", "Chainlink"),
            ("⬡", "MATIC", "Polygon"), ("🔷", "DASH", "Dash"), ("💎", "XMR", "Monero"),
            ("🌐", "ATOM", "Cosmos"), ("⚡", "LTC", "Litecoin"), ("🦊", "BCH", "Bitcoin Cash"),
            ("🧩", "UNI", "Uniswap"), ("🌀", "TRX", "Tron"), ("🎮", "SAND", "The Sandbox"),
            ("👑", "SHIB", "Shiba Inu"), ("🌿", "ALGO", "Algorand"),
        ]
        for emoji, sym, name in top_list:
            text += f"{emoji} **{sym}** — {name}\n"
        text += "\n💡 Just type a coin name!\n📋 `/report BTC` for full report"
        keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── MARKET OVERVIEW ────────────────────────────────────────────────
    if data == "market_overview":
        await query.edit_message_text("📊 **Market Overview**\n\nFetching top coins...", parse_mode=ParseMode.MARKDOWN)
        text = await fetch_market_overview()
        keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data="market_overview"), InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── MY STATS ───────────────────────────────────────────────────────
    if data == "my_stats":
        user_data = db.get_or_create_user(user.id)
        total_signals = user_data.get("total_signals", 0)
        _, used, limit, remaining = db.check_signal_limit(user.id)
        portfolio = db.get_portfolio(user.id)
        invested = sum(p["amount"] * p["buy_price"] for p in portfolio)
        alerts = len(db.get_alerts(user.id))

        text = (
            f"📊 **Your Trading Dashboard**\n\n"
            f"👤 {md_escape(user.first_name or 'Trader')}\n"
            f"🆓 **Plan:** Free\n\n"
            f"📈 **Signals:** {used}/{limit} today ({remaining} remaining)\n"
            f"📊 **All-Time Signals:** {total_signals:,}\n"
            f"💼 **Portfolio Value:** ${invested:,.2f}\n"
            f"🔔 **Active Alerts:** {alerts}\n\n"
            f"💡 `/report BTC` for full analysis"
        )
        keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── PREMIUM MENU ───────────────────────────────────────────────────
    if data == "premium_menu":
        text = (
            "🆓 **HEX TRADES is completely free**\n\n"
            "No payment or premium plan is required.\n"
            "Use `/signal BTC`, `/report BTC`, `/market`, `/portfolio`, or `/alerts`."
        )
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN)
        return

    # ─── REPORT EXAMPLE ─────────────────────────────────────────────────
    if data == "report_example":
        text = (
            "📋 **Full Report Features**\n\n"
            "Use `/report BTC` for complete analysis:\n\n"
            "─── **SIGNAL** ───\n"
            "🎯 BUY/SELL/HOLD with trend\n\n"
            "─── **MARKET DATA** ───\n"
            "💵 Real-time price, 24h change, market cap\n\n"
            "─── **TECHNICAL INDICATORS** ───\n"
            "📊 RSI, MACD, Volume, Bollinger Bands\n\n"
            "─── **TRADE SETUP** ───\n"
            "⚡ Entry, Stop-Loss, R:R Ratio\n\n"
            "─── **RISK ASSESSMENT** ───\n"
            "⚠️ Risk level & position sizing\n\n"
            "─── **EXECUTION PLAN** ───\n"
            "✅ Step-by-step trade plan\n\n"
            "💡 Try it: `/report ETH`"
        )
        keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── PORTFOLIO MENU ─────────────────────────────────────────────────
    if data == "portfolio_menu":
        portfolio = db.get_portfolio(user.id)
        if not portfolio:
            text = (
                "📭 **Portfolio is empty.**\n\n"
                "Add your first investment:\n"
                "`/add BTC 0.5 45000`\n"
                "`/add ETH 2 2800`"
            )
            keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
            await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
            return

        lines = ["💼 **Your Portfolio**\n"]
        total_invested = 0
        total_current = 0

        for i, item in enumerate(portfolio, 1):
            coin = item["coin"]
            amount = item["amount"]
            buy_price = item["buy_price"]
            invested = amount * buy_price
            total_invested += invested
            current_price_data = await fetch_price(coin)
            current_price = current_price_data if isinstance(current_price_data, (int, float)) else 0
            current_value = amount * current_price
            total_current += current_value
            pnl = current_value - invested
            pnl_pct = (pnl / invested * 100) if invested else 0
            pnl_emoji = "🟢" if pnl >= 0 else "🔴"
            lines.append(
                f"{i}. **{coin}** — `{amount:.4f}` @ `${buy_price:,.2f}`\n"
                f"   {pnl_emoji} `${pnl:+,.2f}` ({pnl_pct:+.2f}%)\n"
            )

        total_pnl = total_current - total_invested
        total_pnl_pct = (total_pnl / total_invested * 100) if total_invested else 0
        pnl_emoji = "🟢" if total_pnl >= 0 else "🔴"
        lines.append(f"💵 Invested: `${total_invested:,.2f}` | {pnl_emoji} `${total_pnl:+,.2f}` ({total_pnl_pct:+.2f}%)\n")
        lines.append(f"➕ `/add` | 🗑️ `/remove <id>`")

        keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── ALERTS MENU ────────────────────────────────────────────────────
    if data == "alerts_menu":
        alerts = db.get_alerts(user.id)
        if not alerts:
            text = (
                "🔔 **No active alerts.**\n\n"
                "Set one: `/alert BTC 70000`\n"
                "Or: `/alert ETH 2500 below`"
            )
        else:
            lines = ["🔔 **Your Alerts**\n"]
            for a in alerts:
                dir_symbol = "🔺" if a["direction"] == "above" else "🔻"
                dir_word = "above" if a["direction"] == "above" else "below"
                lines.append(f"{dir_symbol} #{a['id']} **{a['coin']}** — `${a['target_price']:,.2f}` ({dir_word})")
            lines.append(f"\n🗑️ `/removealert <id>` to remove")
            text = "\n".join(lines)

        keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── PREDICT MENU ────────────────────────────────────────────────────
    if data == "predict_menu":
        text = (
            "🔮 **Price Predictor**\n\n"
            "Get AI-powered price predictions for any cryptocurrency.\n\n"
            "Usage: `/predict <coin>`\n"
            "Examples:\n"
            "  `/predict BTC`\n"
            "  `/predict ETH`\n"
            "  `/predict SOL`\n\n"
            "Features:\n"
            "  • Target price prediction\n"
            "  • Direction (BULLISH/BEARISH/NEUTRAL)\n"
            "  • Confidence score\n"
            "  • Timeframe analysis"
        )
        keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── ANALYZE MENU ────────────────────────────────────────────────────
    if data == "analyze_menu":
        text = (
            "🔬 **Deep Analyzer**\n\n"
            "Advanced technical analysis with multiple indicators.\n\n"
            "Usage: `/analyze <coin>`\n"
            "Examples:\n"
            "  `/analyze BTC`\n"
            "  `/analyze ETH`\n"
            "  `/analyze SOL`\n\n"
            "Features:\n"
            "  • RSI (Relative Strength Index)\n"
            "  • MACD (Moving Average Convergence Divergence)\n"
            "  • Bollinger Bands position\n"
            "  • Volume analysis\n"
            "  • Overall sentiment score"
        )
        keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── HELP MENU ──────────────────────────────────────────────────────
    if data == "help_menu":
        text = (
            f"❓ **Quick Help**\n\n"
            f"📊 **Signals:** Type coin name or `/signal BTC`\n"
            f"📋 **Reports:** `/report ETH`\n"
            f"🔮 **Predict:** `/predict BTC`\n"
            f"🔬 **Analyze:** `/analyze ETH`\n"
            f"🏆 **Market:** `/market`\n"
            f"💼 **Portfolio:** `/add BTC 0.5 45000`\n"
            f"🔔 **Alerts:** `/alert BTC 70000`\n"
            f"🆓 **All features are free**\n"
            f"📊 **Stats:** `/stats`\n\n"
            f"Need more? `/help` for full list"
        )
        keyboard = [[InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # ─── AUTO SIGNALS ───────────────────────────────────────────────────
    if data in {"auto_signal_menu", "auto_signal_on", "auto_signal_off"}:
        db.get_or_create_user(user.id, user.username or "", user.first_name or "")
        if data == "auto_signal_on":
            db.set_auto_signals(user.id, True)
        elif data == "auto_signal_off":
            db.set_auto_signals(user.id, False)
        user_data = db.get_or_create_user(user.id)
        enabled = bool(user_data.get("auto_signals", 1))
        state = "🟢 STARTED" if enabled else "🔴 STOPPED"
        text = (
            f"⚡ *Auto Signals* — {state}\n\n"
            "Top coin signals are sent every 5 minutes.\n"
            "Choose whether you want to receive them."
        )
        keyboard = [[InlineKeyboardButton("⏸️ Stop Auto Signals" if enabled else "▶️ Start Auto Signals", callback_data="auto_signal_off" if enabled else "auto_signal_on")],
                    [InlineKeyboardButton("🔙 Home", callback_data="start_menu")]]
        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    # Fallback
    await query.edit_message_text(
        "⚠️ Unknown option. Use /start to restart.",
        parse_mode=ParseMode.MARKDOWN,
    )


# ═══════════════════════════════════════════════════════════════════════════
# ADMIN HANDLERS
# ═══════════════════════════════════════════════════════════════════════════

async def admin_broadcast_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user.id != ADMIN_TELEGRAM_ID:
        await update.message.reply_text("⛔ Unauthorized.")
        return
    if not context.args:
        await update.message.reply_text("Usage: `/broadcast <message>`", parse_mode=ParseMode.MARKDOWN)
        return
    message = " ".join(context.args)
    all_users = db.get_all_users()
    sent = failed = 0
    for u in all_users:
        try:
            await context.bot.send_message(chat_id=u["user_id"], text=f"📢 **HEX TRADES**\n\n{message}", parse_mode=ParseMode.MARKDOWN)
            sent += 1
        except:
            failed += 1
    await update.message.reply_text(f"✅ Broadcast: {sent} sent, {failed} failed, {len(all_users)} total")


async def admin_stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user.id != ADMIN_TELEGRAM_ID:
        await update.message.reply_text("⛔ Unauthorized.")
        return
    total_users = db.get_user_count()
    today_signals = db.get_today_signal_count()
    all_time_signals = db.get_total_signals_all_time()
    top_coins = db.get_top_coins_requested(10)
    text = (
        f"📊 **Admin Dashboard**\n\n"
        f"👥 Users: {total_users:,}\n"
        f"📊 Today: {today_signals:,}\n"
        f"📈 All-Time: {all_time_signals:,}\n"
        f"🪙 Indexed: {coins.total_indexed:,}\n\n"
        f"**AI Stats:**\n"
        f"✅ AI Success: {ai_gen._stats['ai_success']}\n"
        f"❌ AI Failed: {ai_gen._stats['ai_fail']}\n"
        f"⚙️ Fallback: {ai_gen._stats['fallback']}\n\n"
        f"**Top Coins:**\n"
    )
    for name, count in top_coins:
        text += f"• {name}: {count}\n"
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


# ═══════════════════════════════════════════════════════════════════════════
# NEW FEATURE HANDLERS
# ═══════════════════════════════════════════════════════════════════════════

async def predict_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /predict command - AI price prediction."""
    if not context.args:
        await update.message.reply_text(
            "🔮 **Price Predictor**\n\n"
            "Usage: `/predict <coin>`\n"
            "Example: `/predict BTC`\n\n"
            "Get AI-powered price predictions for any cryptocurrency.",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    coin = clean_symbol(context.args[0])
    await update.message.reply_text(f"🔮 Analyzing {coin} for price prediction...", parse_mode=ParseMode.MARKDOWN)
    
    try:
        prediction = await predictor.predict_price(coin)
        
        if "error" in prediction:
            await update.message.reply_text(f"❌ {prediction['error']}", parse_mode=ParseMode.MARKDOWN)
            return
        
        pred_data = prediction["prediction"]
        direction = pred_data["direction"]
        target_price = pred_data["target_price"]
        change_pct = pred_data["price_change_percentage"]
        confidence = prediction["confidence"]
        
        direction_emoji = "📈" if direction == "BULLISH" else "📉" if direction == "BEARISH" else "➡️"
        
        text = (
            f"🔮 **Price Prediction: {coin}**\n\n"
            f"💰 Current: ${prediction['current_price']:,.2f}\n"
            f"🎯 Target: ${target_price:,.2f}\n"
            f"📊 Change: {change_pct:+.2f}%\n"
            f"{direction_emoji} Direction: {direction}\n"
            f"🎲 Confidence: {confidence:.1%}\n"
            f"⏱️ Timeframe: {prediction['timeframe']}\n\n"
            f"⚠️ *Predictions are for educational purposes only. Always do your own research.*"
        )
        
        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        logger.error(f"❌ Predict error: {e}")
        await update.message.reply_text("❌ Failed to generate prediction.", parse_mode=ParseMode.MARKDOWN)


async def analyze_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /analyze command - Deep technical analysis."""
    if not context.args:
        await update.message.reply_text(
            "🔬 **Deep Analyzer**\n\n"
            "Usage: `/analyze <coin>`\n"
            "Example: `/analyze ETH`\n\n"
            "Get advanced technical analysis with multiple indicators.",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    coin = clean_symbol(context.args[0])
    await update.message.reply_text(f"🔬 Performing deep analysis on {coin}...", parse_mode=ParseMode.MARKDOWN)
    
    try:
        analysis = await deep_analyzer.analyze(coin)
        
        if "error" in analysis:
            await update.message.reply_text(f"❌ {analysis['error']}", parse_mode=ParseMode.MARKDOWN)
            return
        
        indicators = analysis["indicators"]
        sentiment = analysis["sentiment"]
        sentiment_emoji = "📈" if sentiment == "BULLISH" else "📉" if sentiment == "BEARISH" else "➡️"
        
        text = (
            f"🔬 **Deep Analysis: {coin}**\n\n"
            f"💰 Current: ${analysis['current_price']:,.2f}\n\n"
            f"─── **Technical Indicators** ───\n"
            f"📊 RSI: {indicators['rsi']['value']:.1f} ({indicators['rsi']['signal']})\n"
            f"📈 MACD: {indicators['macd_signal']}\n"
            f"🎯 Bollinger Bands: {indicators['bollinger_band_position']}\n"
            f"📊 Volume: {indicators['volume_signal']}\n\n"
            f"─── **Overall Sentiment** ───\n"
            f"{sentiment_emoji} {sentiment}\n\n"
            f"📝 **Analysis:**\n{analysis['analysis']}"
        )
        
        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        logger.error(f"❌ Analyze error: {e}")
        await update.message.reply_text("❌ Failed to perform analysis.", parse_mode=ParseMode.MARKDOWN)


async def admin_autosignal_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /autosignal command - Admin only."""
    user = update.effective_user
    
    if user.id != ADMIN_TELEGRAM_ID:
        await update.message.reply_text("❌ Admin only command.", parse_mode=ParseMode.MARKDOWN)
        return
    
    if not context.args:
        await update.message.reply_text(
            "📡 **Auto Signal Sender**\n\n"
            "Usage:\n"
            "`/autosignal enable` - Enable auto signal broadcasting\n"
            "`/autosignal disable` - Disable auto signal broadcasting\n"
            "`/autosignal send` - Send signals immediately\n\n"
            "Target coins: BTC, ETH, SOL, XRP, ADA\n"
            "Interval: Every 4 hours",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    action = context.args[0].lower()
    
    if action == "enable":
        auto_signal_sender.enable()
        await update.message.reply_text("✅ Auto signal sender enabled.", parse_mode=ParseMode.MARKDOWN)
    elif action == "disable":
        auto_signal_sender.disable()
        await update.message.reply_text("⚠️ Auto signal sender disabled.", parse_mode=ParseMode.MARKDOWN)
    elif action == "send":
        await update.message.reply_text("📡 Sending signals to all users...", parse_mode=ParseMode.MARKDOWN)
        # This would need the app instance, which we don't have here
        # In production, this would be called from a background task
        await update.message.reply_text("⚠️ Use background task for sending signals.", parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text("❌ Invalid action. Use enable/disable/send.", parse_mode=ParseMode.MARKDOWN)


# ═══════════════════════════════════════════════════════════════════════════
# ERROR HANDLER
# ═══════════════════════════════════════════════════════════════════════════

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    error = context.error
    logger.error(f"❌ Error: {error}", exc_info=error)
    try:
        if update and update.effective_message:
            await update.effective_message.reply_text("⚠️ An error occurred. Please try again.")
        if ADMIN_TELEGRAM_ID:
            await context.bot.send_message(
                chat_id=ADMIN_TELEGRAM_ID,
                text=f"⚠️ **Bot Error**\n`{str(error)[:500]}`\n`{datetime.utcnow().isoformat()}`",
                parse_mode=ParseMode.MARKDOWN,
            )
    except:
        pass


# ═══════════════════════════════════════════════════════════════════════════
# BINANCE WEBSOCKET CLIENT
# ═══════════════════════════════════════════════════════════════════════════

class BinanceWebSocketClient:
    """Binance public WebSocket client for real-time USDT ticker updates."""

    TOP_STREAM_SYMBOLS = ["BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "AVAX", "LINK", "DOT", "MATIC", "LTC", "BCH", "UNI", "ATOM"]

    def __init__(self):
        self.connected = False
        self.price_cache: Dict[str, float] = {}
        self.change_cache: Dict[str, float] = {}
        self.pair_to_requested: Dict[str, str] = {}
        self.subscriptions = set()

    async def _stream_symbols(self) -> Dict[str, str]:
        symbols = list(dict.fromkeys(self.TOP_STREAM_SYMBOLS + [str(s).upper() for s in self.subscriptions]))
        pair_to_requested: Dict[str, str] = {}
        for symbol in symbols[:60]:
            pair = await binance_pair_for_symbol(symbol)
            if pair:
                pair_to_requested[pair.upper()] = symbol
        self.pair_to_requested = pair_to_requested
        return pair_to_requested

    async def listen(self):
        """Maintain a reconnecting Binance combined ticker stream."""
        backoff = 1
        while True:
            try:
                pair_to_requested = await self._stream_symbols()
                if not pair_to_requested:
                    await asyncio.sleep(30)
                    continue
                streams = "/".join(f"{pair.lower()}@ticker" for pair in pair_to_requested)
                url = f"{BINANCE_WS_URL}/stream?streams={streams}"
                async with websockets.connect(url, ping_interval=20, ping_timeout=20) as ws:
                    self.connected = True
                    backoff = 1
                    logger.info(f"✅ Binance WebSocket connected ({len(pair_to_requested)} pairs)")
                    async for raw in ws:
                        try:
                            payload = json.loads(raw)
                            tick = payload.get("data", payload)
                            pair = str(tick.get("s", "")).upper()
                            if not pair:
                                continue
                            price = float(tick.get("c", 0) or 0)
                            change = float(tick.get("P", 0) or 0)
                            base = self.pair_to_requested.get(pair) or pair.replace("USDT", "")
                            if price > 0:
                                self.price_cache[base] = price
                                self.change_cache[base] = change
                        except Exception:
                            continue
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.connected = False
                logger.warning(f"Binance WebSocket reconnecting after error: {exc}")
                await asyncio.sleep(min(backoff, 30))
                backoff = min(backoff * 2, 30)

    def get_price(self, symbol: str) -> Optional[float]:
        return self.price_cache.get(_normalize_asset_symbol(symbol))

    def get_change(self, symbol: str) -> Optional[float]:
        return self.change_cache.get(_normalize_asset_symbol(symbol))

    async def subscribe_symbol(self, symbol: str):
        self.subscriptions.add(_normalize_asset_symbol(symbol))

    async def connect(self):
        return self.connected

    async def disconnect(self):
        self.connected = False


# Global Binance WebSocket client
binance_ws = BinanceWebSocketClient()


# ═══════════════════════════════════════════════════════════════════════════
# PRICE PREDICTOR MODULE
# ═══════════════════════════════════════════════════════════════════════════

PREDICTION_CONFIGS = {
    "1h": {"interval": "5m", "steps": 12, "minimum": 80, "lookback": 180},
    "4h": {"interval": "15m", "steps": 16, "minimum": 80, "lookback": 180},
    "24h": {"interval": "1h", "steps": 24, "minimum": 72, "lookback": 120},
    "7d": {"interval": "4h", "steps": 42, "minimum": 60, "lookback": 90},
    "30d": {"interval": "1d", "steps": 30, "minimum": 45, "lookback": 90},
}


def normalize_prediction_timeframe(value: str) -> str:
    key = str(value or "24h").strip().lower().replace(" ", "")
    aliases = {
        "1h": "1h", "1hour": "1h", "4h": "4h", "4hours": "4h",
        "24h": "24h", "1d": "24h", "24hours": "24h", "day": "24h",
        "7d": "7d", "1w": "7d", "7days": "7d", "week": "7d",
        "30d": "30d", "1m": "30d", "30days": "30d", "month": "30d",
    }
    return aliases.get(key, "24h")


def _mean(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _stdev(values: List[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = _mean(values)
    return math.sqrt(sum((value - mean) ** 2 for value in values) / len(values))


def _backtest_mae(log_returns: List[float]) -> Optional[float]:
    if len(log_returns) < 12:
        return None
    errors = []
    start = max(10, int(len(log_returns) * 0.65))
    for index in range(start, len(log_returns)):
        predicted = _mean(log_returns[:index])
        errors.append(abs(math.exp(log_returns[index] - predicted) - 1))
    return _mean(errors) if errors else None


class PricePredictor:
    """Transparent drift baseline over real provider candles."""

    def __init__(self):
        self.cache: Dict[str, Tuple[Dict[str, Any], float]] = {}
        self.cache_ttl = 300

    async def predict_price(self, coin: str, timeframe: str = "24h") -> Dict[str, Any]:
        normalized = normalize_prediction_timeframe(timeframe)
        cache_key = f"{coin}_{normalized}"
        if cache_key in self.cache:
            cached_data, timestamp = self.cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                return cached_data

        try:
            record = coins.find_coin_record(coin)
            symbol = _normalize_asset_symbol(str(record.get("symbol") if record else coin))
            name = str(record.get("name") if record else symbol)
            config = PREDICTION_CONFIGS[normalized]
            history = await fetch_coin_history(symbol, config["interval"], min(1000, config["lookback"] + config["steps"] + 30))
            candles = [c for c in history.get("candles", []) if float(c.get("close") or 0) > 0]
            closes = [float(c["close"]) for c in candles]
            if len(closes) < config["minimum"]:
                return {
                    "error": f"At least {config['minimum']} real candles are required for the {normalized} forecast.",
                    "available": False,
                    "symbol": symbol,
                    "name": name,
                    "timeframe": normalized,
                }

            recent = closes[-min(config["lookback"], len(closes)):]
            log_returns = [math.log(recent[i] / recent[i - 1]) for i in range(1, len(recent)) if recent[i - 1] > 0 and recent[i] > 0]
            if len(log_returns) < 20:
                return {"error": "Provider history is insufficient to validate this forecast.", "available": False, "symbol": symbol, "name": name, "timeframe": normalized}

            current_price = recent[-1]
            volatility = _stdev(log_returns)
            horizon_volatility = volatility * math.sqrt(config["steps"])
            ewma_drift = log_returns[0] if log_returns else 0.0
            for value in log_returns:
                ewma_drift = 0.9 * ewma_drift + 0.1 * value
            momentum = _mean(log_returns[-min(20, len(log_returns)):])
            sma20 = _mean(recent[-20:])
            deviation = current_price / sma20 - 1 if sma20 > 0 else 0.0
            per_step_drift = 0.6 * ewma_drift + 0.4 * momentum
            total_log_return = per_step_drift * config["steps"] - 0.2 * deviation
            drift = total_log_return / config["steps"]
            estimated_price = current_price * math.exp(total_log_return)
            lower_bound = current_price * math.exp(total_log_return - (1.96 * horizon_volatility))
            upper_bound = current_price * math.exp(total_log_return + (1.96 * horizon_volatility))
            estimated_change = ((estimated_price / current_price) - 1) * 100
            uncertainty_pct = ((upper_bound - lower_bound) / (2 * estimated_price)) * 100 if estimated_price else 0
            mae = _backtest_mae(log_returns)
            confidence = max(0.35, min(0.9, 0.9 - (mae or 0.08) * 4)) if mae is not None else 0.55
            threshold = max(0.5, uncertainty_pct * 0.12)
            direction = "BULLISH" if estimated_change > threshold else "BEARISH" if estimated_change < -threshold else "NEUTRAL"
            projection = [current_price * math.exp(per_step_drift * step - 0.2 * deviation * (step / config["steps"])) for step in range(1, min(config["steps"], 30) + 1)]

            result = {
                "available": True,
                "coin": symbol,
                "symbol": symbol,
                "name": name,
                "coin_id": record.get("id") if record else None,
                "current_price": round(current_price, 8),
                "prediction": {
                    "direction": direction,
                    "target_price": round(estimated_price, 8),
                    "estimated_price": round(estimated_price, 8),
                    "price_change_percentage": round(estimated_change, 2),
                    "estimated_change": round(estimated_change, 2),
                    "lower_bound": round(lower_bound, 8),
                    "upper_bound": round(upper_bound, 8),
                    "outlook": direction.lower(),
                    "uncertainty_pct": round(uncertainty_pct, 2),
                    "model_version": "drift-v2",
                    "source": history.get("source"),
                    "interval": config["interval"],
                    "steps": config["steps"],
                    "historical_count": len(recent),
                    "projection": [round(value, 8) for value in projection],
                },
                "confidence": round(confidence, 3),
                "backtest_mae_pct": round(mae * 100, 3) if mae is not None else None,
                "timeframe": normalized,
                "timestamp": datetime.utcnow().isoformat(),
            }
            self.cache[cache_key] = (result, time.time())
            return result
        except Exception as exc:
            logger.error(f"❌ Prediction error for {coin}: {exc}")
            return {"error": str(exc), "available": False, "symbol": coin.upper(), "timeframe": normalize_prediction_timeframe(timeframe)}


# Global predictor instance
predictor = PricePredictor()


# ═══════════════════════════════════════════════════════════════════════════
# DEEP ANALYZER MODULE
# ═══════════════════════════════════════════════════════════════════════════

class DeepAnalyzer:
    """Advanced technical analysis engine backed by real candles."""

    async def analyze(self, coin: str) -> Dict[str, Any]:
        try:
            record = coins.find_coin_record(coin)
            symbol = _normalize_asset_symbol(str(record.get("symbol") if record else coin))
            name = str(record.get("name") if record else symbol)
            history = await fetch_coin_history(symbol, "1h", 120)
            candles = [c for c in history.get("candles", []) if float(c.get("close") or 0) > 0]
            ticker = await get_coin_price(symbol)
            closes = [float(c["close"]) for c in candles]
            current_price = float((ticker or {}).get("current_price") or (closes[-1] if closes else 0) or 0)
            if current_price <= 0:
                return {"error": "Could not fetch price data", "available": False}

            volumes = [float(c.get("volume") or 0) for c in candles]
            lows = [float(c.get("low") or 0) for c in candles if float(c.get("low") or 0) > 0]
            highs = [float(c.get("high") or 0) for c in candles if float(c.get("high") or 0) > 0]
            enough = len(closes) >= 30

            rsi_value = TechnicalAnalyzer.calculate_rsi(closes) if enough else 50.0
            rsi_signal = "OVERBOUGHT" if rsi_value > 70 else "OVERSOLD" if rsi_value < 30 else "NEUTRAL"
            macd_signal = TechnicalAnalyzer.calculate_macd(closes) if len(closes) >= 26 else "NEUTRAL"
            bb_raw = TechnicalAnalyzer.analyze_bollinger(closes) if enough else "MIDDLE"
            bb_position = {"UPPER": "UPPER_BAND", "LOWER": "LOWER_BAND"}.get(bb_raw, "MIDDLE")
            volume_trend = TechnicalAnalyzer.analyze_volume(volumes) if len(volumes) >= 6 else "NEUTRAL"
            total_volume = float((ticker or {}).get("total_volume") or 0)
            volume_signal = "HIGH" if total_volume >= 1_000_000_000 else "MODERATE" if total_volume >= 100_000_000 else "LOW"
            if volume_trend == "INCREASING":
                volume_signal = f"{volume_signal}_RISING"
            elif volume_trend == "DECREASING":
                volume_signal = f"{volume_signal}_FALLING"

            sentiment = self._calculate_sentiment(
                {"signal": rsi_signal},
                macd_signal,
                bb_position,
                "HIGH" if volume_signal.startswith("HIGH") else "MODERATE" if volume_signal.startswith("MODERATE") else "LOW",
                float((ticker or {}).get("price_change_percentage_24h") or 0),
            )

            support = min(lows[-20:]) if lows else current_price * 0.95
            resistance = max(highs[-20:]) if highs else current_price * 1.05
            sma20 = _mean(closes[-20:]) if len(closes) >= 20 else None
            sma50 = _mean(closes[-50:]) if len(closes) >= 50 else None
            momentum = ((closes[-1] / closes[-11]) - 1) * 100 if len(closes) >= 11 and closes[-11] else 0.0
            log_returns = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes)) if closes[i - 1] > 0 and closes[i] > 0]
            volatility = _stdev(log_returns) * math.sqrt(24 * 365) * 100 if len(log_returns) > 1 else 0.0

            return {
                "available": True,
                "coin": symbol,
                "symbol": symbol,
                "name": name,
                "coin_id": record.get("id") if record else None,
                "current_price": round(current_price, 8),
                "price_change_24h": round(float((ticker or {}).get("price_change_percentage_24h") or 0), 2),
                "market_cap": (ticker or {}).get("market_cap"),
                "total_volume_24h": total_volume or None,
                "high_24h": (ticker or {}).get("high_24h"),
                "low_24h": (ticker or {}).get("low_24h"),
                "indicators": {
                    "rsi": {"value": round(rsi_value, 2), "signal": rsi_signal},
                    "macd_signal": macd_signal,
                    "bollinger_band_position": bb_position,
                    "volume_signal": volume_signal,
                    "volume_trend": volume_trend,
                    "moving_average_20": round(sma20, 8) if sma20 else None,
                    "moving_average_50": round(sma50, 8) if sma50 else None,
                    "support": round(support, 8) if support else None,
                    "resistance": round(resistance, 8) if resistance else None,
                    "momentum": round(momentum, 2),
                    "volatility": round(volatility, 2),
                },
                "sentiment": sentiment,
                "analysis": self._generate_analysis_text(sentiment, rsi_value, rsi_signal, macd_signal, bb_position, volume_signal),
                "source": history.get("source"),
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as exc:
            logger.error(f"❌ Deep analysis error for {coin}: {exc}")
            return {"error": str(exc), "available": False}

    def _calculate_sentiment(self, rsi: Dict[str, Any], macd: str, bb: str, volume: str, change_24h: float = 0.0) -> str:
        bullish_signals = 0
        bearish_signals = 0
        if rsi.get("signal") == "OVERSOLD":
            bullish_signals += 1
        elif rsi.get("signal") == "OVERBOUGHT":
            bearish_signals += 1
        if macd == "BULLISH":
            bullish_signals += 1
        elif macd == "BEARISH":
            bearish_signals += 1
        if bb in {"LOWER_BAND", "LOWER"}:
            bullish_signals += 1
        elif bb in {"UPPER_BAND", "UPPER"}:
            bearish_signals += 1
        if volume.startswith("HIGH"):
            bullish_signals += 0.5
        if change_24h > 3:
            bullish_signals += 1
        elif change_24h < -3:
            bearish_signals += 1
        if bullish_signals > bearish_signals:
            return "BULLISH"
        if bearish_signals > bullish_signals:
            return "BEARISH"
        return "NEUTRAL"

    def _generate_analysis_text(self, sentiment: str, rsi_value: float, rsi_signal: str, macd: str, bb: str, volume: str) -> str:
        return (
            f"Overall sentiment: {sentiment}. "
            f"RSI(14) is {rsi_value:.1f}, indicating {rsi_signal.lower()}. "
            f"MACD momentum is {macd.lower()}. "
            f"Price is near the {bb.lower().replace('_', ' ')} Bollinger zone with {volume.lower().replace('_', ' ')} volume."
        )


# Global deep analyzer instance
deep_analyzer = DeepAnalyzer()


# ═══════════════════════════════════════════════════════════════════════════
# SHARED SIGNAL GENERATION
# ═══════════════════════════════════════════════════════════════════════════

async def generate_signal(coin: str) -> Optional[str]:
    coin_id = coins.find_coin(coin)
    if not coin_id:
        return None
    market_data = await fetch_market_data(coin_id) or {}
    try:
        history = await fetch_coin_history(coin, "1h", 120)
        market_data["candles"] = history.get("candles", [])
        market_data["history_source"] = history.get("source")
    except Exception:
        pass
    try:
        ticker = await get_coin_price(coin)
        if ticker:
            market_data.update({
                "current_price": ticker.get("current_price"),
                "price_change_percentage_24h": ticker.get("price_change_percentage_24h"),
                "market_cap": ticker.get("market_cap"),
                "total_volume": ticker.get("total_volume"),
                "high_24h": ticker.get("high_24h"),
                "low_24h": ticker.get("low_24h"),
                "binance": ticker,
            })
    except Exception:
        pass
    return await ai_gen.generate_signal_report(coin, market_data)


# ═══════════════════════════════════════════════════════════════════════════
# AUTOMATIC SIGNAL SENDER
# ═══════════════════════════════════════════════════════════════════════════

class AutoSignalSender:
    """Automatic signal broadcasting system."""
    
    def __init__(self):
        self.enabled = False
        self.target_coins = ["BTC", "ETH", "SOL", "XRP", "ADA"]
        self.last_sent = {}
        self.interval_hours = 4  # Send signals every 4 hours
    
    async def send_auto_signals(self, app: Application):
        """Send automatic signals to all users."""
        if not self.enabled:
            return
        
        logger.info("📡 Sending automatic signals...")
        
        # Get all users
        users = db.get_all_users()
        
        for coin in self.target_coins:
            # Check if enough time has passed since last signal
            if coin in self.last_sent:
                hours_since_last = (datetime.utcnow() - self.last_sent[coin]).total_seconds() / 3600
                if hours_since_last < self.interval_hours:
                    continue
            
            try:
                # Generate signal
                signal_data = await generate_signal(coin)
                if not signal_data:
                    continue
                
                # Send to all users
                success_count = 0
                for user in users:
                    try:
                        await app.bot.send_message(
                            chat_id=user['user_id'],
                            text=f"📊 **Auto Signal: {coin}**\n\n{signal_data}",
                            parse_mode=ParseMode.MARKDOWN
                        )
                        success_count += 1
                    except Exception as e:
                        logger.error(f"❌ Failed to send to user {user['user_id']}: {e}")
                
                self.last_sent[coin] = datetime.utcnow()
                logger.info(f"✅ Auto signal for {coin} sent to {success_count} users")
                
                # Rate limiting between coins
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"❌ Auto signal error for {coin}: {e}")
    
    def enable(self):
        """Enable auto signal sending."""
        self.enabled = True
        logger.info("✅ Auto signal sender enabled")
    
    def disable(self):
        """Disable auto signal sending."""
        self.enabled = False
        logger.info("⚠️ Auto signal sender disabled")


# Global auto signal sender instance
auto_signal_sender = AutoSignalSender()


# ═══════════════════════════════════════════════════════════════════════════
# ALERT MONITORING SYSTEM
# ═══════════════════════════════════════════════════════════════════════════

async def alert_monitor_loop(app: Optional[Application] = None):
    """Background task to monitor and trigger price alerts."""
    logger.info("🔔 Alert monitoring system started")
    bot = app.bot if app and getattr(app, "bot", None) else (Bot(BOT_TOKEN) if BOT_TOKEN else None)
    ws_task = asyncio.create_task(binance_ws.listen())

    while True:
        try:
            alerts = db.get_all_active_alerts()
            for alert in alerts:
                binance_ws.subscriptions.add(alert.get("coin", ""))
            if alerts:
                logger.info(f"🔍 Checking {len(alerts)} active alerts")

                for alert in alerts:
                    try:
                        current_price = binance_ws.get_price(alert["coin"]) if binance_ws.connected else None
                        if current_price is None:
                            coin_data = await get_coin_price(alert["coin"])
                            current_price = coin_data.get("current_price") if coin_data else None

                        if current_price:
                            target_price = alert["target_price"]
                            direction = alert["direction"]

                            triggered = False
                            if direction == "above" and current_price >= target_price:
                                triggered = True
                            elif direction == "below" and current_price <= target_price:
                                triggered = True

                            if triggered and bot:
                                await bot.send_message(
                                    chat_id=alert["user_id"],
                                    text=(
                                        f"🔔 **Price Alert Triggered!**\n\n"
                                        f"🪙 {alert['coin']}\n"
                                        f"🎯 Target: ${target_price:,.2f}\n"
                                        f"💰 Current: ${current_price:,.2f}\n"
                                        f"📈 Direction: {direction.upper()}\n\n"
                                        f"Alert #{alert['id']} has been triggered!\n"
                                        f"Developed by @Erenvk18"
                                    ),
                                    parse_mode=ParseMode.MARKDOWN,
                                )

                            if triggered:
                                db.mark_alert_triggered(alert["id"])
                                logger.info(f"✅ Alert #{alert['id']} triggered for {alert['coin']} at ${current_price}")

                                if alert.get("recurring", 0) == 1:
                                    await asyncio.sleep(60)
                                    db.reset_recurring_alert(alert["id"])
                                    logger.info(f"🔄 Recurring alert #{alert['id']} reset")

                    except Exception as e:
                        logger.error(f"❌ Error checking alert {alert['id']}: {e}")

            await asyncio.sleep(30)

        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error(f"❌ Alert monitor error: {e}")
            await asyncio.sleep(60)


# ═══════════════════════════════════════════════════════════════════════════
# TOP COIN SIGNAL LOOP (every 5 minutes)
# ═══════════════════════════════════════════════════════════════════════════

TOP_SIGNAL_COINS = ["BTC", "ETH", "SOL", "XRP", "ADA", "DOGE", "DOT", "AVAX", "LINK", "MATIC", "DASH", "XMR", "ATOM", "LTC", "BCH", "UNI", "TRX", "SAND", "SHIB", "ALGO"]
_top_signal_index = 0
_top_signals_runtime_enabled = TOP_SIGNALS_ENABLED


async def _broadcast_coin_signal(bot, symbol: str) -> bool:
    """Broadcast a compact technical signal for one coin to all users."""
    record = coins.find_coin_record(symbol)
    resolved = _normalize_asset_symbol(str(record.get("symbol") if record else symbol))
    if not resolved:
        return False
    name = str(record.get("name") if record else resolved)
    try:
        analysis = await deep_analyzer.analyze(resolved)
    except Exception:
        analysis = {}
    ticker = None
    try:
        ticker = await get_coin_price(resolved)
    except Exception:
        pass
    sentiment = str(analysis.get("sentiment") or "NEUTRAL").upper() if isinstance(analysis, dict) and analysis.get("available") else "NEUTRAL"
    signal = {"BULLISH": "BUY", "BEARISH": "SELL"}.get(sentiment, "HOLD")
    price = (analysis.get("current_price") if isinstance(analysis, dict) else None) or (ticker or {}).get("current_price")
    change = (ticker or {}).get("price_change_percentage_24h") or (analysis.get("price_change_24h") if isinstance(analysis, dict) else None)
    price_text = f"${price:,.4f}".rstrip("0").rstrip(".") if isinstance(price, (int, float)) else "N/A"
    text = (
        "⚡ *TOP COIN SIGNAL*\n\n"
        f"🪙 *{md_escape(name)}* ({md_escape(resolved)})\n"
        f"💰 Price: {price_text}"
        + (f"  ({float(change):+.2f}% 24h)" if isinstance(change, (int, float)) else "")
        + f"\n📊 Sentiment: {sentiment} → Signal: *{signal}*\n"
    )
    insight = str(analysis.get("analysis") or "").strip() if isinstance(analysis, dict) else ""
    if insight:
        text += f"🔎 {md_escape(insight[:180])}\n"
    text += "\n_Updates every 5 min • market data, not financial advice_\nDeveloped by @Erenvk18"

    users = db.get_auto_signal_users()
    sent = 0
    for user in users:
        try:
            await bot.send_message(chat_id=user["user_id"], text=text, parse_mode=ParseMode.MARKDOWN)
            sent += 1
        except Exception as exc:
            logger.debug(f"Top signal skipped for user {user.get('user_id')}: {exc}")
        await asyncio.sleep(0.05)
    logger.info(f"⚡ Top coin signal {resolved} ({signal}) sent to {sent}/{len(users)} users")
    return sent > 0


async def top_coin_signal_loop(app: Optional[Application] = None):
    """Rotate through TOP_SIGNAL_COINS and broadcast a signal every 5 minutes."""
    global _top_signal_index
    bot = app.bot if app and getattr(app, "bot", None) else (Bot(BOT_TOKEN) if BOT_TOKEN else None)
    if not bot:
        logger.warning("⚡ Top coin signal loop disabled: no bot token")
        return
    logger.info(f"⚡ Top coin signal loop started ({TOP_SIGNAL_MIN_SECONDS}-{TOP_SIGNAL_MAX_SECONDS}s interval, {len(TOP_SIGNAL_COINS)} coins)")  # default: every 5 minutes
    await asyncio.sleep(20)
    while True:
        try:
            if _top_signals_runtime_enabled:
                coin = TOP_SIGNAL_COINS[_top_signal_index % len(TOP_SIGNAL_COINS)]
                _top_signal_index += 1
                await _broadcast_coin_signal(bot, coin)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error(f"❌ Top coin signal error: {exc}")
        await asyncio.sleep(random.randint(TOP_SIGNAL_MIN_SECONDS, TOP_SIGNAL_MAX_SECONDS))


async def top_signal_admin_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin command: /topsignal on|off|status|send [COIN]"""
    global _top_signals_runtime_enabled, _top_signal_index
    user = update.effective_user
    if not user or user.id != ADMIN_TELEGRAM_ID:
        await update.message.reply_text("❌ Admin only command.", parse_mode=ParseMode.MARKDOWN)
        return
    args = [arg.upper() for arg in (context.args or [])]
    action = args[0].lower() if args else "status"
    if action in {"on", "enable"}:
        _top_signals_runtime_enabled = True
        await update.message.reply_text("✅ Top coin auto signals enabled.", parse_mode=ParseMode.MARKDOWN)
    elif action in {"off", "disable", "stop"}:
        _top_signals_runtime_enabled = False
        await update.message.reply_text("⚠️ Top coin auto signals disabled.", parse_mode=ParseMode.MARKDOWN)
    elif action == "send":
        coin = args[1] if len(args) > 1 else TOP_SIGNAL_COINS[_top_signal_index % len(TOP_SIGNAL_COINS)]
        _top_signal_index += 1
        await update.message.reply_text(f"📡 Sending top coin signal for {coin}...", parse_mode=ParseMode.MARKDOWN)
        await _broadcast_coin_signal(context.bot, coin)
    else:
        state = "🟢 ON" if _top_signals_runtime_enabled else "🔴 OFF"
        await update.message.reply_text(
            f"⚡ *Top Coin Auto Signals* — {state}\n\n"
            f"Coins: {', '.join(TOP_SIGNAL_COINS)}\n"
            f"Interval: every {TOP_SIGNAL_MIN_SECONDS // 60} minute(s)\n\n"
            "Usage:\n"
            "`/topsignal on` — enable\n"
            "`/topsignal off` — disable\n"
            "`/topsignal send [COIN]` — send now",
            parse_mode=ParseMode.MARKDOWN,
        )


# ═══════════════════════════════════════════════════════════════════════════
# FASTAPI WEBHOOK SERVER
# ═══════════════════════════════════════════════════════════════════════════

# Create FastAPI app for webhook endpoint and Mini App API
webhook_app = FastAPI()

if MINI_APP_URL and MINI_APP_URL not in CORS_ORIGINS:
    CORS_ORIGINS.append(MINI_APP_URL)
if CORS_ORIGINS:
    webhook_app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Accept", "Content-Type"],
    )


def _api_error(status_code: int, message: str, code: str = "api_error"):
    return JSONResponse(status_code=status_code, content={"error": {"code": code, "message": message}})


def _parse_user_id(value: Any) -> Optional[int]:
    try:
        user_id = int(str(value))
        return user_id if user_id > 0 else None
    except (TypeError, ValueError):
        return None


def _market_list(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    return snapshot.get("coins", [])


async def _enrich_portfolio(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    enriched = []
    for item in items:
        current_price = None
        try:
            market = await get_coin_price(item.get("coin", ""))
            current_price = market.get("current_price") if market else None
        except Exception:
            current_price = None
        invested = float(item.get("amount") or 0) * float(item.get("buy_price") or 0)
        current_value = float(item.get("amount") or 0) * float(current_price or 0)
        pnl = current_value - invested
        enriched.append({
            **item,
            "current_price": current_price,
            "current_value": round(current_value, 8) if current_price is not None else None,
            "pnl": round(pnl, 8) if current_price is not None else None,
            "pnl_pct": round((pnl / invested) * 100, 2) if invested and current_price is not None else None,
        })
    return enriched


async def _signal_payload(symbol: str) -> Dict[str, Any]:
    record = coins.find_coin_record(symbol)
    coin_id = record.get("id") if record else coins.find_coin(symbol)
    if not coin_id:
        raise HTTPException(status_code=404, detail={"error": {"code": "asset_not_found", "message": f"Coin '{symbol}' not found."}})
    asset_symbol = _normalize_asset_symbol(str(record.get("symbol") if record else symbol))
    market_data = await fetch_market_data(coin_id) or {}
    try:
        history = await fetch_coin_history(asset_symbol, "1h", 120)
        market_data["candles"] = history.get("candles", [])
        market_data["history_source"] = history.get("source")
        market_data["history_interval"] = history.get("interval")
        market_data["history_updated_at"] = history.get("updated_at")
    except Exception as exc:
        logger.warning(f"Signal history unavailable for {symbol}: {exc}")
    try:
        prediction = await predictor.predict_price(asset_symbol, "24h")
        market_data["prediction"] = prediction.get("prediction") if isinstance(prediction, dict) else None
    except Exception:
        market_data["prediction"] = None
    try:
        ticker = await get_coin_price(asset_symbol)
        if ticker:
            market_data.update({
                "current_price": ticker.get("current_price"),
                "price_change_percentage_24h": ticker.get("price_change_percentage_24h"),
                "market_cap": ticker.get("market_cap"),
                "total_volume": ticker.get("total_volume"),
                "high_24h": ticker.get("high_24h"),
                "low_24h": ticker.get("low_24h"),
                "binance": ticker,
            })
    except Exception:
        pass
    report = await ai_gen.generate_signal_report(asset_symbol, market_data)
    indicators = TechnicalAnalyzer.generate_technical_indicators(asset_symbol, market_data)
    match = re.search(r"SIGNAL:\s*(BUY|SELL|HOLD)", report, re.IGNORECASE)
    return {
        "symbol": asset_symbol,
        "name": record.get("name") if record else asset_symbol,
        "coin_id": coin_id,
        "signal": match.group(1).upper() if match else "HOLD",
        "report": report,
        "indicators": vars(indicators),
        "prediction": market_data.get("prediction"),
        "market": {
            "current_price": market_data.get("current_price") or (market_data.get("market_data", {}).get("current_price") or {}).get("usd"),
            "price_change_24h": market_data.get("price_change_percentage_24h") or market_data.get("market_data", {}).get("price_change_percentage_24h"),
            "market_cap": market_data.get("market_cap") or (market_data.get("market_data", {}).get("market_cap") or {}).get("usd"),
            "total_volume": market_data.get("total_volume") or (market_data.get("market_data", {}).get("total_volume") or {}).get("usd"),
            "high_24h": market_data.get("high_24h") or (market_data.get("market_data", {}).get("high_24h") or {}).get("usd"),
            "low_24h": market_data.get("low_24h") or (market_data.get("market_data", {}).get("low_24h") or {}).get("usd"),
            "source": market_data.get("history_source") or market_data.get("binance", {}).get("source"),
        },
        "updated_at": datetime.utcnow().isoformat(),
    }


@webhook_app.get("/")
async def mini_app_index():
    if INDEX_HTML_PATH.exists():
        return FileResponse(INDEX_HTML_PATH, media_type="text/html")
    return _api_error(404, "Mini App frontend is not installed.", "frontend_missing")


@webhook_app.get("/miniapp")
async def mini_app_alias():
    return await mini_app_index()


@webhook_app.get("/api/health")
async def api_health():
    return {
        "status": "healthy",
        "service": "HEX_TRADES",
        "version": "1.1",
        "binance": {"rest": bool(BINANCE_REST_URL), "websocket": binance_ws.connected},
        "coins_indexed": coins.total_indexed,
        "timestamp": datetime.utcnow().isoformat(),
    }


@webhook_app.get("/api/market")
@webhook_app.get("/api/markets")
async def api_market(limit: int = Query(100, ge=1, le=250)):
    try:
        snapshot = await fetch_market_snapshot(limit)
        return _market_list(snapshot)
    except Exception as exc:
        return _api_error(503, str(exc), "market_unavailable")


@webhook_app.get("/api/market/overview")
@webhook_app.get("/api/markets/overview")
async def api_market_overview(limit: int = Query(100, ge=1, le=250)):
    try:
        return await fetch_market_snapshot(limit)
    except Exception as exc:
        return _api_error(503, str(exc), "market_unavailable")


@webhook_app.get("/api/market/global")
async def api_market_global():
    try:
        snapshot = await fetch_market_snapshot(1)
        return {"global": snapshot.get("global", {}), "fear_greed": snapshot.get("fear_greed", {}), "source": snapshot.get("source"), "updated_at": snapshot.get("updated_at")}
    except Exception as exc:
        return _api_error(503, str(exc), "market_unavailable")


@webhook_app.get("/api/market/trending")
async def api_market_trending(limit: int = Query(20, ge=1, le=100)):
    snapshot = await fetch_market_snapshot(100)
    coins_list = sorted(_market_list(snapshot), key=lambda item: item.get("total_volume") or 0, reverse=True)[:limit]
    return {"coins": coins_list, "source": snapshot.get("source"), "updated_at": snapshot.get("updated_at")}


@webhook_app.get("/api/market/gainers")
async def api_market_gainers(limit: int = Query(20, ge=1, le=100)):
    snapshot = await fetch_market_snapshot(100)
    coins_list = sorted([c for c in _market_list(snapshot) if (c.get("price_change_percentage_24h") or 0) > 0], key=lambda item: item.get("price_change_percentage_24h") or 0, reverse=True)[:limit]
    return {"coins": coins_list, "source": snapshot.get("source"), "updated_at": snapshot.get("updated_at")}


@webhook_app.get("/api/market/losers")
async def api_market_losers(limit: int = Query(20, ge=1, le=100)):
    snapshot = await fetch_market_snapshot(100)
    coins_list = sorted([c for c in _market_list(snapshot) if (c.get("price_change_percentage_24h") or 0) < 0], key=lambda item: item.get("price_change_percentage_24h") or 0)[:limit]
    return {"coins": coins_list, "source": snapshot.get("source"), "updated_at": snapshot.get("updated_at")}


@webhook_app.get("/api/coins/search")
async def api_coin_search(q: str = Query("", min_length=1)):
    return {"assets": [{"id": c.get("id"), "symbol": str(c.get("symbol", "")).upper(), "name": c.get("name")} for c in coins.search(q, 20)]}


@webhook_app.get("/api/coins/{coin}")
async def api_coin_detail(coin: str):
    market = await get_coin_price(coin)
    if not market:
        return _api_error(404, "Asset not found.", "asset_not_found")
    record = coins.find_coin_record(coin)
    detail = await fetch_market_data(record.get("id")) if record else None
    return {"asset": {**(record or {}), **market}, "market_data": detail}


@webhook_app.get("/api/price/{coin}")
async def api_price(coin: str):
    market = await get_coin_price(coin)
    if not market:
        return _api_error(404, "Asset not found.", "asset_not_found")
    return market


@webhook_app.get("/api/coins/{coin}/history")
@webhook_app.get("/api/history/{coin}")
async def api_history(coin: str, interval: str = "1h", limit: int = Query(120, ge=20, le=1000)):
    try:
        return await fetch_coin_history(coin, interval, limit)
    except Exception as exc:
        return _api_error(503, str(exc), "history_unavailable")


@webhook_app.get("/api/coins/{coin}/chart")
async def api_chart(coin: str, interval: str = "1d", limit: int = Query(120, ge=20, le=1000)):
    return await api_history(coin, interval, limit)


@webhook_app.get("/api/coins/{coin}/indicators")
async def api_indicators(coin: str, interval: str = "1h"):
    try:
        history = await fetch_coin_history(coin, interval, 160)
        indicators = TechnicalAnalyzer.generate_technical_indicators(coin, {"candles": history.get("candles", [])})
        return {**vars(indicators), "source": history.get("source"), "interval": interval, "updated_at": history.get("updated_at")}
    except Exception as exc:
        return _api_error(503, str(exc), "indicators_unavailable")


@webhook_app.get("/api/analysis/{coin}")
@webhook_app.get("/api/coins/{coin}/analysis")
async def api_analysis(coin: str):
    result = await deep_analyzer.analyze(coin)
    if result.get("error"):
        return _api_error(503, result["error"], "analysis_unavailable")
    return result


@webhook_app.get("/api/signal/{coin}")
@webhook_app.get("/api/report/{coin}")
async def api_signal(coin: str):
    try:
        return await _signal_payload(coin)
    except HTTPException:
        raise
    except Exception as exc:
        return _api_error(503, str(exc), "signal_unavailable")


@webhook_app.get("/api/prediction/{coin}")
@webhook_app.get("/api/predict/{coin}")
@webhook_app.get("/api/predictions/{coin}")
async def api_prediction(coin: str, timeframe: str = "24h", horizon: str = ""):
    try:
        result = await predictor.predict_price(coin, horizon or timeframe)
        if result.get("error"):
            return _api_error(503, result["error"], "prediction_unavailable")
        return result
    except Exception as exc:
        return _api_error(503, str(exc), "prediction_unavailable")


@webhook_app.get("/api/coins/{coin}/orderbook")
async def api_orderbook(coin: str, limit: int = Query(20, ge=5, le=100)):
    record = coins.find_coin_record(coin)
    symbol = _normalize_asset_symbol(str(record.get("symbol") if record else coin))
    pair = await binance_pair_for_symbol(symbol)
    if not pair:
        return _api_error(404, "No Binance USDT market for this asset.", "binance_market_not_found")
    try:
        return await fetch_binance_depth(pair, limit)
    except Exception as exc:
        return _api_error(503, str(exc), "orderbook_unavailable")


@webhook_app.get("/api/portfolio")
async def api_portfolio_get(user_id: str = Query(...)):
    parsed_user_id = _parse_user_id(user_id)
    if not parsed_user_id:
        return _api_error(400, "A numeric user_id is required.", "invalid_user")
    try:
        db.get_or_create_user(parsed_user_id)
        return await _enrich_portfolio(db.get_portfolio(parsed_user_id))
    except Exception as exc:
        return _api_error(503, str(exc), "portfolio_unavailable")


@webhook_app.post("/api/portfolio")
async def api_portfolio_post(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return _api_error(400, "Invalid JSON payload.", "invalid_payload")
    parsed_user_id = _parse_user_id(payload.get("user_id"))
    coin = _normalize_asset_symbol(str(payload.get("symbol") or payload.get("coin") or ""))
    try:
        amount = float(payload.get("amount"))
        buy_price = float(payload.get("buy_price", payload.get("entry_price")))
    except (TypeError, ValueError):
        return _api_error(400, "Amount and entry price must be numeric.", "invalid_portfolio")
    if not parsed_user_id or not coin or amount <= 0 or buy_price <= 0:
        return _api_error(400, "user_id, coin, amount, and entry price are required.", "invalid_portfolio")
    if not coins.find_coin_record(coin):
        return _api_error(404, "Coin not found in the indexed market dataset.", "asset_not_found")
    try:
        db.get_or_create_user(parsed_user_id)
        notes = str(payload.get("notes") or "")
        item_id = db.add_portfolio_item(parsed_user_id, coin, amount, buy_price, notes)
        return {"ok": True, "id": item_id}
    except Exception as exc:
        return _api_error(503, str(exc), "portfolio_unavailable")


@webhook_app.delete("/api/portfolio/{item_id}")
async def api_portfolio_delete(item_id: int, user_id: str = Query(...)):
    parsed_user_id = _parse_user_id(user_id)
    if not parsed_user_id:
        return _api_error(400, "A numeric user_id is required.", "invalid_user")
    try:
        deleted = db.delete_portfolio_item(item_id, parsed_user_id)
        return {"ok": deleted}
    except Exception as exc:
        return _api_error(503, str(exc), "portfolio_unavailable")


@webhook_app.get("/api/alerts")
async def api_alerts_get(user_id: str = Query(...)):
    parsed_user_id = _parse_user_id(user_id)
    if not parsed_user_id:
        return _api_error(400, "A numeric user_id is required.", "invalid_user")
    try:
        alerts = db.get_alerts(parsed_user_id)
        for alert in alerts:
            try:
                market = await get_coin_price(alert.get("coin", ""))
                alert["current_price"] = market.get("current_price") if market else None
            except Exception:
                alert["current_price"] = None
        return alerts
    except Exception as exc:
        return _api_error(503, str(exc), "alerts_unavailable")


@webhook_app.post("/api/alerts")
async def api_alerts_post(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return _api_error(400, "Invalid JSON payload.", "invalid_payload")
    parsed_user_id = _parse_user_id(payload.get("user_id"))
    coin = _normalize_asset_symbol(str(payload.get("coin") or payload.get("symbol") or ""))
    try:
        target_price = float(payload.get("target_price", payload.get("price", payload.get("target"))))
    except (TypeError, ValueError):
        target_price = 0.0
    direction = str(payload.get("direction") or "above").lower()
    recurring = 1 if str(payload.get("recurring", "")).lower() in {"1", "true", "yes", "recurring"} else 0
    if not parsed_user_id or not coin or target_price <= 0 or direction not in {"above", "below"}:
        return _api_error(400, "user_id, coin, target price, and direction are required.", "invalid_alert")
    record = coins.find_coin_record(coin)
    if not record and not await binance_pair_for_symbol(coin):
        return _api_error(404, "Coin not found in the indexed market dataset.", "asset_not_found")
    try:
        db.get_or_create_user(parsed_user_id)
        alert_id = db.add_alert(parsed_user_id, coin, target_price, direction, recurring)
        return {"ok": True, "id": alert_id, "alert": {"id": alert_id, "coin": coin, "target_price": target_price, "direction": direction, "recurring": recurring, "user_id": parsed_user_id}}
    except Exception as exc:
        return _api_error(503, str(exc), "alerts_unavailable")


@webhook_app.delete("/api/alerts/{alert_id}")
async def api_alerts_delete(alert_id: int, user_id: str = Query(...)):
    parsed_user_id = _parse_user_id(user_id)
    if not parsed_user_id:
        return _api_error(400, "A numeric user_id is required.", "invalid_user")
    try:
        deleted = db.remove_alert(alert_id, parsed_user_id)
        return {"ok": deleted}
    except Exception as exc:
        return _api_error(503, str(exc), "alerts_unavailable")


@webhook_app.get("/api/auto-signals")
async def api_auto_signals_get(user_id: str = Query(...)):
    parsed_user_id = _parse_user_id(user_id)
    if not parsed_user_id:
        return _api_error(400, "A numeric user_id is required.", "invalid_user")
    try:
        user = db.get_or_create_user(parsed_user_id)
        return {
            "user_id": parsed_user_id,
            "enabled": bool(user.get("auto_signals", 1)),
            "interval_seconds": TOP_SIGNAL_MIN_SECONDS,
            "interval_minutes": TOP_SIGNAL_MIN_SECONDS // 60,
        }
    except Exception as exc:
        return _api_error(503, str(exc), "auto_signals_unavailable")


@webhook_app.post("/api/auto-signals")
async def api_auto_signals_post(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return _api_error(400, "Invalid JSON payload.", "invalid_payload")
    parsed_user_id = _parse_user_id(payload.get("user_id"))
    enabled = payload.get("enabled")
    if not parsed_user_id or not isinstance(enabled, bool):
        return _api_error(400, "user_id and boolean enabled are required.", "invalid_auto_signals")
    try:
        db.get_or_create_user(parsed_user_id)
        db.set_auto_signals(parsed_user_id, enabled)
        return {"ok": True, "user_id": parsed_user_id, "enabled": enabled, "interval_seconds": TOP_SIGNAL_MIN_SECONDS, "interval_minutes": TOP_SIGNAL_MIN_SECONDS // 60}
    except Exception as exc:
        return _api_error(503, str(exc), "auto_signals_unavailable")


@webhook_app.get("/api/stats")
async def api_stats(user_id: str = Query(...)):
    parsed_user_id = _parse_user_id(user_id)
    if not parsed_user_id:
        return _api_error(400, "A numeric user_id is required.", "invalid_user")
    try:
        user = db.get_or_create_user(parsed_user_id)
        portfolio = await _enrich_portfolio(db.get_portfolio(parsed_user_id))
        alerts = db.get_alerts(parsed_user_id)
        invested = sum(float(item.get("amount") or 0) * float(item.get("buy_price") or 0) for item in portfolio)
        current_value = sum(float(item.get("current_value") or 0) for item in portfolio if item.get("current_value") is not None)
        return {
            "user_id": parsed_user_id,
            "signals_today": db.check_signal_limit(parsed_user_id)[1],
            "total_signals": user.get("total_signals", 0),
            "portfolio_count": len(portfolio),
            "portfolio_invested": round(invested, 8),
            "portfolio_current_value": round(current_value, 8),
            "portfolio_pnl": round(current_value - invested, 8),
            "alerts_count": len(alerts),
        }
    except Exception as exc:
        return _api_error(503, str(exc), "stats_unavailable")


@webhook_app.post("/webhook")
async def telegram_webhook(request: Request):
    """Handle Telegram webhook updates."""
    # Verify secret token if configured
    if TELEGRAM_WEBHOOK_SECRET:
        secret_token = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if secret_token != TELEGRAM_WEBHOOK_SECRET:
            raise HTTPException(status_code=403, detail="Invalid secret token")
    
    try:
        update_data = await request.json()
        # Process the update through the Telegram bot application
        bot_app = request.app.state.bot_app
        if bot_app:
            # Create Update object from JSON
            update = Update.de_json(update_data, bot_app.bot)
            # Process the update
            await bot_app.process_update(update)
        return JSONResponse(content={"status": "ok"})
    except Exception as e:
        logger.error(f"❌ Webhook error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@webhook_app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "CRYPTO_PLUS", "version": "1.0"}


# ═══════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

def main():
    print("""
╔══════════════════════════════════════════════════════╗
║        🚀  CRYPTO PLUS v1.0 — MINI APP READY 🚀     ║
║    Professional Crypto Signal Bot                   ║
║                                                      ║
║  📊 Market Tracker — Live prices                     ║
║  💼 Portfolio Tracker — Track investments            ║
║  🔔 Price Alerts — Automatic monitoring              ║
║  📱 Mini App — Full web app integration              ║
║  📋 Full Reports — RSI, MACD, Risk Assessment        ║
║  🎯 BUY/SELL/HOLD Signals — AI + Fallback            ║
║  ✅ 17,500+ coins indexed                           ║
║  ✅ All menu buttons working                         ║
║                                                      ║
║  Press Ctrl+C to stop                               ║
╚══════════════════════════════════════════════════════╝
    """)

    if not BOT_TOKEN:
        logger.critical("❌ BOT_TOKEN not set!")
        print("❌ BOT_TOKEN missing! Create .env file.")
        return

    print("📦 Initializing database...")
    try:
        db.initialize()
        print(f"✅ Database ready: {DB_PATH}")
    except Exception as e:
        logger.critical(f"❌ Database failed: {e}")
        print(f"❌ Database error: {e}")
        return

    print("📦 Loading CoinGecko dataset...")
    try:
        if coins.load():
            print(f"✅ {coins.total_indexed:,} coins indexed")
        else:
            print("⚠️ Coin dataset empty")
    except Exception as e:
        logger.error(f"❌ Coin loading: {e}")
        print(f"❌ Coin error: {e}")
        return

    if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
        logger.info("ℹ️ Razorpay keys not configured — free mode remains active")

    # Start background alert monitoring
    print("🔔 Starting alert monitoring system...")
    alert_monitor_task = None  # Will be started after app is built

    print("🔧 Building bot application...")
    defaults = Defaults(parse_mode=ParseMode.MARKDOWN)

    app = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .defaults(defaults)
        .concurrent_updates(True)
        .build()
    )

    # Store app reference for webhook
    webhook_app.state.bot_app = app

    # Core commands
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("signal", signal_command_handler))
    app.add_handler(CommandHandler("report", report_command_handler))
    app.add_handler(CommandHandler("market", market_handler))
    app.add_handler(CommandHandler("stats", stats_handler))
    app.add_handler(CommandHandler("top", top_handler))
    app.add_handler(CommandHandler("help", help_handler))

    # Premium
    app.add_handler(CommandHandler("premium", premium_command_handler))

    # Portfolio
    app.add_handler(CommandHandler("portfolio", portfolio_handler))
    app.add_handler(CommandHandler("add", portfolio_add_handler))
    app.add_handler(CommandHandler("remove", portfolio_remove_handler))

    # Alerts
    app.add_handler(CommandHandler("alert", alert_handler))
    app.add_handler(CommandHandler("alerts", alerts_list_handler))
    app.add_handler(CommandHandler("removealert", alert_remove_handler))

    # Admin
    app.add_handler(CommandHandler("broadcast", admin_broadcast_handler))
    app.add_handler(CommandHandler("adminstats", admin_stats_handler))
    app.add_handler(CommandHandler("autosignal", admin_autosignal_handler))
    app.add_handler(CommandHandler("topsignal", top_signal_admin_handler))

    # New Features
    app.add_handler(CommandHandler("predict", predict_handler))
    app.add_handler(CommandHandler("analyze", analyze_handler))

    # Message & photo handlers
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))

    # Callback handler for all inline buttons
    app.add_handler(CallbackQueryHandler(callback_handler))

    # Error
    app.add_error_handler(error_handler)

    ai_status = "✅ OpenRouter" if OPENROUTER_API_KEY else "⚠️ Fallback Only"
    raz_status = "✅ Razorpay" if RAZORPAY_KEY_ID else "⚠️ Not Configured"
    mini_app_status = "✅ Configured" if MINI_APP_URL else "⚠️ Not Configured"
    webhook_status = "✅ Webhook Mode" if PUBLIC_BASE_URL and TELEGRAM_WEBHOOK_SECRET else "⚠️ Polling Mode"

    print(f"""
╔══════════════════════════════════════════════════════╗
║       🚀  CRYPTO PLUS v1.0 is RUNNING! 🚀           ║
║                                                      ║
║  📊 DB:        SQLite ({DB_PATH.name})              ║
║  🪙 Coins:     {coins.total_indexed:>6,} indexed               ║
║  🤖 AI:        {ai_status:30s}║
║  💰 Payments:  {raz_status:30s}║
║  📱 Mini App:  {mini_app_status:30s}║
║  🔗 Webhook:   {webhook_status:30s}║
║  🆓 Access:    Full free mode enabled                 ║
║                                                      ║
║  ✅ All menu buttons work perfectly                  ║
║  Press Ctrl+C to stop                               ║
╚══════════════════════════════════════════════════════╝
    """)

    logger.info("🚀 CRYPTO PLUS v1.0 running...")

    try:
        # Use webhook mode if configured, otherwise use polling
        if PUBLIC_BASE_URL and TELEGRAM_WEBHOOK_SECRET:
            webhook_url = f"{PUBLIC_BASE_URL}/webhook"
            logger.info(f"🔗 Setting webhook: {webhook_url}")
            asyncio.run(app.bot.set_webhook(
                url=webhook_url,
                secret_token=TELEGRAM_WEBHOOK_SECRET
            ))
            logger.info("✅ Webhook configured successfully")
            
            # Run FastAPI server with webhook
            config = uvicorn.Config(
                webhook_app,
                host="0.0.0.0",
                port=8000,
                log_level="info"
            )
            server = uvicorn.Server(config)
            logger.info("🌐 FastAPI webhook/Mini App server starting on port 8000")

            async def serve_with_alert_monitor():
                monitor_task = asyncio.create_task(alert_monitor_loop(app))
                signal_task = asyncio.create_task(top_coin_signal_loop(app))
                try:
                    await server.serve()
                finally:
                    monitor_task.cancel()
                    signal_task.cancel()

            asyncio.run(serve_with_alert_monitor())
        else:
            logger.info("📡 Running in polling mode")

            def run_api_server():
                server_config = uvicorn.Config(webhook_app, host="0.0.0.0", port=8000, log_level="info")
                asyncio.run(uvicorn.Server(server_config).serve())

            def run_alert_monitor():
                asyncio.run(alert_monitor_loop(None))

            def run_top_signals():
                asyncio.run(top_coin_signal_loop(None))

            threading.Thread(target=run_api_server, name="hex-api", daemon=True).start()
            threading.Thread(target=run_alert_monitor, name="hex-alert-monitor", daemon=True).start()
            threading.Thread(target=run_top_signals, name="hex-top-signals", daemon=True).start()
            logger.info("🌐 Mini App API serving on http://localhost:8000")
            logger.info("🔔 Alert monitoring and Binance stream running in background")
            app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True, bootstrap_retries=10)
    except (KeyboardInterrupt, SystemExit):
        logger.info("🛑 Bot stopped")
        print("\n🛑 CRYPTO PLUS stopped.")
    except Exception as e:
        logger.critical(f"❌ Fatal: {e}", exc_info=True)
        print(f"\n❌ Fatal error: {e}")


if __name__ == "__main__":
    main()