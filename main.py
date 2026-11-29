import os
import gc
import json
import time
import asyncio
import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telethon import TelegramClient, events, functions, types
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError

# --- LOGGING (Minimal RAM footprint) ---
logging.basicConfig(level=logging.WARNING, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("Userbot5")

# --- CONFIGURATION & CREDENTIALS ---
# Render Env Vars mein API_ID / API_HASH hon toh wo use honge, warna default valid keys chalengi
API_ID = int(os.environ.get("API_ID", 2040))
API_HASH = os.environ.get("API_HASH", "b18441a1ff607e10a989891a5462e627")

INITIAL_SESSIONS = {
    # PRIMARY ACCOUNT (Isse *set_session chalega & Saved Messages mein backup rahega)
    "acc1": os.environ.get(
        "SESSION_1",
        "1BVtsOLwBu7MlAul6aus_Dqc-NYeZYb5HzuH4U3tv9BLx7niAQUkiEA4FegpUXFkVyJvWHIChOHyDNhyXnBgqUIHhNXUOH1Q8dhUNBZ3B1eUXCg4AJUG0JwYLC0u0r_zDDbeth-vC3AdTdsincSJKSv9PMvYlTgoAyLlCFfSkhUxZ0Ng6tgmdz0hRhfVBDMrJAOn7rzeC6hTwIiVQNMMI10uYk-6fzqDdpLqAbWRlyFd7fYIZhquSTbXsDN0AFHOVSF3mv0Hh8qDw1be4-Y6Wh4e7d0ZemA9I2P1u4Hq8uAM5yUsKL6Tkj3U8Yfg7aki1Rm-5z-eN3KgIyTjkjaxeFl6GlVZIdAU="
    ),
    "acc2": os.environ.get(
        "SESSION_2",
        "1BVtsOIwBuzirqArO5vBy70DEEnenKzALvheZ9vqQwkwjW-4lndYHX7L_iCuTrpr7u0lqoWBXbBr4_XDMAsalrydcW0LM1TU21gWzJgRwgkARO__DAlcHIys5JQ5hSyrVQqq8eIY8zPJyFI7k0KMZV3yJo121bFpzgnORMj-YNK7l00g96ih9z-G4PbZpvGgObrtZMGxeu8rQ64kXALuHj4S5e924zV3u9MdtxX2QEQ27D6504oWjnjIVcB1bScNDK5ezHbBttJ9VWP6gERigXILpeBTnPuDYS_c8UCwhOAZFeeSCLYrAFtDOI8Dqrceo-u-NXsgu_76UdJUZ6weJlTKjIUCBA7w="
    ),
    "acc3": os.environ.get(
        "SESSION_3",
        "1BVtsOJcBu17g7yxmN3Pgny33Jwdc1dLAoQOeU_lziXEU6jBGIwlSwVph6_lPmOXPTi-9K3qA6HaSiIeiekW0zQ37zUPAGl9hI1yTTZ0mnyv0npZTaygrOunNtBZ7XgXFunqVbJfbepABApnJMdSg4J7loF33A9ZPQMbCohaBjC30ewWHDd01mA7SpdhD69Jcir3NP8mDMU89TJ_MaOQ2rTWnX7b9d5IwSivIa_zMopujOY6bAPUIJAvIi3hkJJY-yHLfEtj97OWq6dh23uZGVSOKBmeiJjJ6bWAYN9kHGs4RDIY3OuA-gjyHsSrWHlyBm6EvffP5uuqfbjHtQiEFOtaCVwWBXg0="
    ),
    "acc4": os.environ.get(
        "SESSION_4",
        "1BVtsOHABu1fba1ngqBUltmcvczZBg2eq9DAVjWEGh9i2bS_U6JfoF9zifptnjSn8nRSK_RlTST-GTX0gBEm0BTQLWWLf3JqslbDcGlLzsZowZiWaL0zwE5AshqgUNFIxN56FlAQDd0TY29Zzd4LnranOjC7TM0HObLwG7yiMXy4iTRsrYQNHJS1sYw-4yh3_ytc8pMC7pzCu-v8pxDCJZbec2hgwjE82NbN_YSeAORa3PBCPMz_km4a663Ka47j89Qw8IWtbg_vTxsGQnfFPPGdk48v3hwMg-lG6nbFs5a8gStL3LDF346NIOT8h23fTYbM8IzV2qFEKmhsE68FKo5fCtLai-X4="
    ),
    "acc5": os.environ.get(
        "SESSION_5",
        "1AZWarzQBuwboQHEImyNT4oHajE00iteyOOzwFbjQp7Q1MjrO_eNZQWVZTtazEq4XKA6NqtthiFDBrsbwNAXRK0UnO_6cpUEiFhvjQF4ozme9D33B82nwJyAKs1KpU6ZaABDieJLsvX31_rXgmxGBIyG-XzoikSIjniWNW7Fv_0_Y9SOu0aN9xL_K3C2VDAO-0tXVM_qdwS7irl1VqEsR0SD_Gq7O4C7m1A3YAbHobcnasCKqaA5nnLTp-E1xTEHODJDjRObD8hT0lw_U5SjEVDg5APAn2oWH4GyRqhrS45Fgzr_MBsWBkYGZAMYaqXIxrncrSUPaFlu0eSG4T6scbvo-Ouuucx4="
    ),
}

PORT = int(os.environ.get("PORT", 10000))
BACKUP_TAG = "#USERBOT_5_STATE_BACKUP"
START_TIME = time.time()


def clean_session_str(raw: str) -> str:
    """Invisible Unicode spaces (U+3164, U+200B) aur whitespace hatata hai."""
    if not raw:
        return ""
    return raw.strip(" \n\r\t\u3164\u200b")


# --- GLOBAL STATE (Per-Account Isolated) ---
STATE = {
    "sessions": {k: clean_session_str(v) for k, v in INITIAL_SESSIONS.items()},
    "accounts": {}
}

CLIENTS = {}
SPAM_TASKS = {}
SAVE_LOCK = asyncio.Lock()


def ensure_acc_state(slot: str):
    if slot not in STATE["accounts"]:
        STATE["accounts"][slot] = {
            "muteall": False,
            "muted_users": [],
            "targets": {},
            "react_targets": {},
            "react_all": "",
            "gc_lock": {}
        }
    return STATE["accounts"][slot]


# =====================================================================
# 1. BUILT-IN ZERO-DEPENDENCY HEALTH SERVER (NO aiohttp NEEDED)
# =====================================================================

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK - 5.py Userbot Running")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        # HTTP logs suppress karein taaki Render logs clean rahein aur RAM bache
        return


def start_web_server_thread():
    """Background daemon thread mein lightweight HTTP server chalata hai."""
    try:
        server = HTTPServer(("0.0.0.0", PORT), HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        print(f"🌐 Built-in health server listening on port {PORT}")
    except Exception as e:
        print(f"⚠️ Web server warning: {e}")


# =====================================================================
# 2. PERMANENT SETTINGS & SESSIONS PERSISTENCE (TELEGRAM SAVED MESSAGES)
# =====================================================================

async def save_state():
    """Settings aur updated sessions ko Primary Account (acc1) ke Saved Messages mein save karta hai."""
    primary = CLIENTS.get("acc1")
    if not primary or not primary.is_connected():
        return

    async with SAVE_LOCK:
        try:
            compact_json = json.dumps(STATE, separators=(",", ":"), ensure_ascii=False)
            payload = f"{BACKUP_TAG}\n```json\n{compact_json}\n```"

            if len(payload) > 4050:
                for acc in STATE["accounts"].values():
                    if len(acc["muted_users"]) > 50:
                        acc["muted_users"] = acc["muted_users"][-50:]
                compact_json = json.dumps(STATE, separators=(",", ":"), ensure_ascii=False)
                payload = f"{BACKUP_TAG}\n```json\n{compact_json}\n```"

            async for msg in primary.iter_messages("me", search=BACKUP_TAG, limit=1):
                if msg.text != payload:
                    await msg.edit(payload)
                return

            sent = await primary.send_message("me", payload)
            try:
                await sent.pin(notify=False)
            except Exception:
                pass
        except Exception as e:
            logger.error(f"Save state error: {e}")


async def load_state():
    """Render restart ya 15-min sleep ke baad Saved Messages se purani settings + sessions restore karta hai."""
    primary = CLIENTS.get("acc1")
    if not primary or not primary.is_connected():
        return

    try:
        async for msg in primary.iter_messages("me", search=BACKUP_TAG, limit=1):
            if msg.text and "```json\n" in msg.text:
                raw = msg.text.split("```json\n", 1)[1].split("\n```", 1)[0]
                loaded = json.loads(raw)

                saved_sessions = loaded.get("sessions", {})
                for k, v in saved_sessions.items():
                    cleaned = clean_session_str(v)
                    if cleaned:
                        STATE["sessions"][k] = cleaned

                saved_accounts = loaded.get("accounts", {})
                for slot, cfg in saved_accounts.items():
                    base = ensure_acc_state(slot)
                    base.update(cfg)

                print("✅ Purani settings aur sessions Telegram Saved Messages se restore ho gayi!")
                return
    except Exception as e:
        logger.error(f"Load state error: {e}")


# =====================================================================
# 3. HANDLERS REGISTRATION (PER-ACCOUNT ISOLATED)
# =====================================================================

def register_handlers(client: TelegramClient, slot: str):
    ensure_acc_state(slot)

    # ---------------- PRIMARY ACCOUNT ONLY: LIVE SESSION REPLACE ----------------
    if slot == "acc1":
        @client.on(events.NewMessage(outgoing=True, pattern=r"^\*set_session\s+(acc[1-5])\s+(.+)\$"))
        async def cmd_set_session(event):
            target_slot = event.pattern_match.group(1).lower()
            new_sess = clean_session_str(event.pattern_match.group(2))

            await event.edit(f"⏳ `{target_slot}` ka session string update aur verify ho raha hai...")
            try:
                test_client = TelegramClient(
                    StringSession(new_sess),
                    API_ID,
                    API_HASH,
                    receive_updates=True,
                    entity_cache_limit=50,
                    flood_sleep_threshold=30
                )
                await test_client.connect()
                if not await test_client.is_user_authorized():
                    await test_client.disconnect()
                    await event.edit(f"❌ `{target_slot}` ke liye diya gaya session string invalid ya expired hai.")
                    return

                me = await test_client.get_me()

                old_client = CLIENTS.get(target_slot)
                if old_client:
                    try:
                        await old_client.disconnect()
                    except Exception:
                        pass
                    del old_client
                    gc.collect()

                CLIENTS
