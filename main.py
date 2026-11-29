import os
import re
import gc
import sys
import json
import time
import asyncio
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from telethon import TelegramClient, events, functions, types, utils
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError

# --- LOGGING (Minimal RAM & Instant Flush for Render Logs) ---
logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s - %(levelname)s - %(message)s",
    stream=sys.stdout
)
logger = logging.getLogger("Userbot5")

# --- SAFE CREDENTIALS PARSING ---
_raw_api_id = (os.environ.get("API_ID") or "").strip()
API_ID = int(_raw_api_id) if _raw_api_id.isdigit() else 2040
API_HASH = (os.environ.get("API_HASH") or "").strip() or "b18441a1ff607e10a989891a5462e627"

_raw_port = (os.environ.get("PORT") or "").strip()
PORT = int(_raw_port) if _raw_port.isdigit() else 10000

INITIAL_SESSIONS = {
    # PRIMARY ACCOUNT (acc1)
    "acc1": (os.environ.get("SESSION_1") or "").strip() or (
        "1BVtsOLwBu7MlAul6aus_Dqc-NYeZYb5HzuH4U3tv9BLx7niAQUkiEA4FegpUXFkVyJvWHIChOHyDNhyXnBgqUIHhNXUOH1Q8dhUNBZ3B1eUXCg4AJUG0JwYLC0u0r_zDDbeth-vC3AdTdsincSJKSv9PMvYlTgoAyLlCFfSkhUxZ0Ng6tgmdz0hRhfVBDMrJAOn7rzeC6hTwIiVQNMMI10uYk-6fzqDdpLqAbWRlyFd7fYIZhquSTbXsDN0AFHOVSF3mv0Hh8qDw1be4-Y6Wh4e7d0ZemA9I2P1u4Hq8uAM5yUsKL6Tkj3U8Yfg7aki1Rm-5z-eN3KgIyTjkjaxeFl6GlVZIdAU="
    ),
    "acc2": (os.environ.get("SESSION_2") or "").strip() or (
        "1BVtsOIwBuzirqArO5vBy70DEEnenKzALvheZ9vqQwkwjW-4lndYHX7L_iCuTrpr7u0lqoWBXbBr4_XDMAsalrydcW0LM1TU21gWzJgRwgkARO__DAlcHIys5JQ5hSyrVQqq8eIY8zPJyFI7k0KMZV3yJo121bFpzgnORMj-YNK7l00g96ih9z-G4PbZpvGgObrtZMGxeu8rQ64kXALuHj4S5e924zV3u9MdtxX2QEQ27D6504oWjnjIVcB1bScNDK5ezHbBttJ9VWP6gERigXILpeBTnPuDYS_c8UCwhOAZFeeSCLYrAFtDOI8Dqrceo-u-NXsgu_76UdJUZ6weJlTKjIUCBA7w="
    ),
    "acc3": (os.environ.get("SESSION_3") or "").strip() or (
        "1BVtsOJcBu17g7yxmN3Pgny33Jwdc1dLAoQOeU_lziXEU6jBGIwlSwVph6_lPmOXPTi-9K3qA6HaSiIeiekW0zQ37zUPAGl9hI1yTTZ0mnyv0npZTaygrOunNtBZ7XgXFunqVbJfbepABApnJMdSg4J7loF33A9ZPQMbCohaBjC30ewWHDd01mA7SpdhD69Jcir3NP8mDMU89TJ_MaOQ2rTWnX7b9d5IwSivIa_zMopujOY6bAPUIJAvIi3hkJJY-yHLfEtj97OWq6dh23uZGVSOKBmeiJjJ6bWAYN9kHGs4RDIY3OuA-gjyHsSrWHlyBm6EvffP5uuqfbjHtQiEFOtaCVwWBXg0="
    ),
    "acc4": (os.environ.get("SESSION_4") or "").strip() or (
        "1BVtsOHABu1fba1ngqBUltmcvczZBg2eq9DAVjWEGh9i2bS_U6JfoF9zifptnjSn8nRSK_RlTST-GTX0gBEm0BTQLWWLf3JqslbDcGlLzsZowZiWaL0zwE5AshqgUNFIxN56FlAQDd0TY29Zzd4LnranOjC7TM0HObLwG7yiMXy4iTRsrYQNHJS1sYw-4yh3_ytc8pMC7pzCu-v8pxDCJZbec2hgwjE82NbN_YSeAORa3PBCPMz_km4a663Ka47j89Qw8IWtbg_vTxsGQnfFPPGdk48v3hwMg-lG6nbFs5a8gStL3LDF346NIOT8h23fTYbM8IzV2qFEKmhsE68FKo5fCtLai-X4="
    ),
    "acc5": (os.environ.get("SESSION_5") or "").strip() or (
        "1AZWarzQBuwboQHEImyNT4oHajE00iteyOOzwFbjQp7Q1MjrO_eNZQWVZTtazEq4XKA6NqtthiFDBrsbwNAXRK0UnO_6cpUEiFhvjQF4ozme9D33B82nwJyAKs1KpU6ZaABDieJLsvX31_rXgmxGBIyG-XzoikSIjniWNW7Fv_0_Y9SOu0aN9xL_K3C2VDAO-0tXVM_qdwS7irl1VqEsR0SD_Gq7O4C7m1A3YAbHobcnasCKqaA5nnLTp-E1xTEHODJDjRObD8hT0lw_U5SjEVDg5APAn2oWH4GyRqhrS45Fgzr_MBsWBkYGZAMYaqXIxrncrSUPaFlu0eSG4T6scbvo-Ouuucx4="
    ),
}

BACKUP_TAG = "#USERBOT_5_STATE_BACKUP"
START_TIME = time.time()


def clean_session_str(raw: str) -> str:
    if not raw:
        return ""
    return raw.strip(" \n\r\t\u3164\u200b\ufeff")


DEFAULT_GC_MSGS = [
    "Hey @ProfileName, bolo kya kaam hai?",
    "Abhi busy hoon @ProfileName, baad mein dekhta hoon.",
    "@ProfileName message mil gaya, wait karo.",
    "Kya scene hai @ProfileName?",
    "@ProfileName thodi der mein reply karta hoon."
]

DEFAULT_DM_MSGS = [
    "Hey @ProfileName, abhi offline hoon.",
    "@ProfileName message dekh liya, thodi der mein baat karte hain.",
    "Busy hoon @ProfileName, urgent ho toh call karna.",
    "@ProfileName baad mein reply karunga.",
    "Okay @ProfileName, noted!"
]

DEFAULT_NC_TITLES = [
    "⚡ SYSTEM ONLINE ⚡",
    "🔥 UNSTOPPABLE MODE 🔥",
    "👑 KING IS HERE 👑",
    "💀 NO MERCY 💀",
    "🚀 SPEED 100X 🚀"
]

# --- GLOBAL STATE (Strictly Per-Account Isolated & Saved in Telegram) ---
STATE = {
    "sessions": {k: clean_session_str(v) for k, v in INITIAL_SESSIONS.items()},
    "enabled": {"acc1": True, "acc2": True, "acc3": True, "acc4": True, "acc5": True},
    "accounts": {}
}

CLIENTS = {}
CLIENT_RUN_TASKS = {}
SLOT_USER_IDS = {}
OWN_USER_IDS = set()
NC_TASKS = {}
NC_WIZARD = {}
SPAM_TASKS = {}
ROTATION_IDX = {}
SAVE_LOCK = None


def ensure_acc_state(slot: str):
    if slot not in STATE["accounts"]:
        STATE["accounts"][slot] = {
            "pin_chats": [],
            "pin_all": False,
            "pin_except": [],
            "pindel_chats": [],
            "pindel_all": False,
            "nc_titles": list(DEFAULT_NC_TITLES),
            "nc_active": {},
            "gc_lock": {},
            "delname_chats": [],
            "target_delname": [],
            "target_nc_reply": [],
            "target_nc_mute": [],
            "target_nc_lock": [],
            "target_reply_rot": [],
            "targets_custom": {},
            "target_mute": [],
            "target_lock": [],
            "unmuted_exceptions": [],
            "replyall_chats": [],
            "gc_msgs": list(DEFAULT_GC_MSGS),
            "mutegc_chats": [],
            "lockall_chats": [],
            "dm_reply_chats": [],
            "dm_msgs": list(DEFAULT_DM_MSGS),
            "dm_mute_chats": [],
            "dm_lock_chats": [],
            "muteall": False,
            "react_targets": {},
            "react_all": "",
            "react_all_chats": {},
            "custom_cmds": {}
        }
    else:
        acc = STATE["accounts"][slot]
        acc.setdefault("unmuted_exceptions", [])
        acc.setdefault("custom_cmds", {})
    return STATE["accounts"][slot]


# =====================================================================
# 1. INSTANT THREADED HEALTH SERVER (SO_REUSEADDR — CRONJOB KEEP-ALIVE)
# =====================================================================

class ReusableHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        connected = sum(1 for c in CLIENTS.values() if c and c.is_connected())
        self.send_response(200)
        self.send_header("Content-type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(f"OK - 5.py Running | Connected: {connected}/5".encode("utf-8"))

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        return


def start_web_server_thread():
    try:
        server = ReusableHTTPServer(("0.0.0.0", PORT), HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        print(f"🌐 Health server bound on 0.0.0.0:{PORT}", flush=True)
    except Exception as e:
        print(f"⚠️ Web server warning: {e}", flush=True)


# =====================================================================
# 2. PERMANENT SETTINGS & SESSIONS PERSISTENCE (TELEGRAM SAVED MESSAGES)
# =====================================================================

async def save_state():
    global SAVE_LOCK
    primary = CLIENTS.get("acc1")
    if not primary or not primary.is_connected():
        return

    if SAVE_LOCK is None:
        SAVE_LOCK = asyncio.Lock()

    async with SAVE_LOCK:
        try:
            compact_json = json.dumps(STATE, separators=(",", ":"), ensure_ascii=False)
            payload = f"{BACKUP_TAG}\n```json\n{compact_json}\n```"

            if len(payload) > 4050:
                for acc in STATE["accounts"].values():
                    for k in ["target_mute", "target_lock", "target_reply_rot", "pin_chats", "unmuted_exceptions"]:
                        if len(acc.get(k, [])) > 30:
                            acc[k] = acc[k][-30:]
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
    primary = CLIENTS.get("acc1")
    if not primary or not primary.is_connected():
        return

    try:
        async for msg in primary.iter_messages("me", search=BACKUP_TAG, limit=1):
            if msg.text and "```json\n" in msg.text:
                raw = msg.text.split("```json\n", 1)[1].split("\n```", 1)[0]
                loaded = json.loads(raw)

                for k, v in loaded.get("sessions", {}).items():
                    cleaned = clean_session_str(v)
                    if cleaned:
                        STATE["sessions"][k] = cleaned

                if "enabled" in loaded:
                    STATE["enabled"].update(loaded["enabled"])

                for slot, cfg in loaded.get("accounts", {}).items():
                    base = ensure_acc_state(slot)
                    base.update(cfg)

                print("✅ Purani per-account settings, custom commands aur sessions restore ho gayi!", flush=True)
                return
    except Exception as e:
        logger.error(f"Load state error: {e}")


# =====================================================================
# 3. HELPER FUNCTIONS (REMOTE CHAT RESOLVER, USER RESOLVER, NC LOOP)
# =====================================================================

def _extract_peer_token(tok: str) -> str:
    tok = tok.strip()
    if "t.me/" in tok:
        part = tok.split("t.me/", 1)[1].strip("/").split("/")[0]
        if part and not part.startswith("+"):
            return f"@{part}"
    return tok


async def resolve_target_chat(client: TelegramClient, event, arg_str: str = ""):
    arg_str = (arg_str or "").strip()
    if not arg_str:
        return event.chat_id, ""

    tokens = arg_str.split()
    last_tok = _extract_peer_token(tokens[-1])
    if last_tok.startswith("@") or re.match(r"^-?\d{5,}$", last_tok):
        try:
            ent = await client.get_entity(int(last_tok) if last_tok.lstrip("-").isdigit() else last_tok)
            cid = utils.get_peer_id(ent)
            remaining = " ".join(tokens[:-1]).strip()
            return cid, remaining
        except Exception:
            if last_tok.lstrip("-").isdigit():
                return int(last_tok), " ".join(tokens[:-1]).strip()

    return event.chat_id, arg_str


async def resolve_target_user(client: TelegramClient, event, arg_str: str = ""):
    if event.is_reply:
        rep = await event.get_reply_message()
        if rep and rep.sender_id:
            return str(rep.sender_id)
    arg_str = (arg_str or "").strip()
    if arg_str:
        tok = _extract_peer_token(arg_str.split()[0])
        try:
            ent = await client.get_entity(int(tok) if tok.lstrip("-").isdigit() else tok)
            return str(ent.id)
        except Exception:
            if tok.lstrip("-").isdigit():
                return tok
    return None


def next_rotating_reply(slot: str, scope_key: str, templates: list, sender) -> str:
    idx_key = f"{slot}_{scope_key}"
    idx = ROTATION_IDX.get(idx_key, 0) % len(templates)
    ROTATION_IDX[idx_key] = idx + 1
    msg = templates[idx]
    name = "User"
    if sender:
        first = getattr(sender, "first_name", "") or getattr(sender, "title", "") or "User"
        username = getattr(sender, "username", None)
        name = f"@{username}" if username else first
    return msg.replace("@ProfileName", name)


async def set_chat_title_safe(client: TelegramClient, chat_id: int, title: str):
    try:
        await client(functions.channels.EditTitleRequest(channel=chat_id, title=title))
    except Exception:
        try:
            await client(functions.messages.EditChatTitleRequest(chat_id=abs(chat_id), title=title))
        except Exception:
            pass


def start_nc_loop(client: TelegramClient, slot: str, chat_id: int, titles: list):
    task_key = f"{slot}_{chat_id}"
    if task_key in NC_TASKS and not NC_TASKS[task_key].done():
        NC_TASKS[task_key].cancel()

    async def _worker():
        i = 0
        while True:
            try:
                title = titles[i % len(titles)]
                await set_chat_title_safe(client, chat_id, title)
                i += 1
                await asyncio.sleep(3.5)
            except FloodWaitError as fw:
                await asyncio.sleep(fw.seconds + 1)
            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(5)

    NC_TASKS[task_key] = asyncio.create_task(_worker())


def stop_nc_loop(slot: str, chat_id: int):
    task_key = f"{slot}_{chat_id}"
    if task_key in NC_TASKS and not NC_TASKS[task_key].done():
        NC_TASKS[task_key].cancel()
    NC_TASKS.pop(task_key, None)


# =====================================================================
# 4. PERSISTENT MTPROTO RUNNER & SAFE CLIENT CONNECTOR
# =====================================================================

def keep_client_alive(slot: str, client: TelegramClient):
    """Telethon socket loop ko active rakhta hai taaki 5 min baad updates band na hon."""
    old_task = CLIENT_RUN_TASKS.get(slot)
    if old_task and not old_task.done():
        old_task.cancel()

    async def _runner():
        while STATE["enabled"].get(slot, True) and CLIENTS.get(slot) is client:
            try:
                if not client.is_connected():
                    await client.connect()
                await client.catch_up()
                await client.run_until_disconnected()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"⚠️ {slot} socket dropped ({e}), reconnecting in 3s...", flush=True)
                await asyncio.sleep(3)

    CLIENT_RUN_TASKS[slot] = asyncio.create_task(_runner())


async def connect_client_safe(slot: str, session_str: str):
    cleaned = clean_session_str(session_str)
    if not cleaned:
        return None

    try:
        client = TelegramClient(
            StringSession(cleaned),
            API_ID,
            API_HASH,
            entity_cache_limit=50,
            flood_sleep_threshold=30,
            connection_retries=-1,
            retry_delay=2,
            auto_reconnect=True
        )
        await client.connect()
        if not await client.is_user_authorized():
            await client.disconnect()
            print(f"⚠️ {slot}: Session unauthorized/expired.", flush=True)
            return None

        me = await client.get_me()
        if me:
            SLOT_USER_IDS[slot] = me.id
            OWN_USER_IDS.add(me.id)
        return client
    except BaseException as e:
        print(f"⚠️ {slot} connection error (skipped safely): {e}", flush=True)
        return None


# =====================================================================
# 5. STRICTLY ISOLATED PER-ACCOUNT HANDLERS
# =====================================================================

def register_handlers(client: TelegramClient, slot: str):
    cfg = ensure_acc_state(slot)
    my_uid = SLOT_USER_IDS.get(slot)

    def is_self_command(event) -> bool:
        if not event.out:
            return False
        if my_uid and event.sender_id and event.sender_id != my_uid:
            return False
        return True

    # Restore active NC loops ONLY for this slot
    for cid_str, titles in list(cfg.get("nc_active", {}).items()):
        if titles:
            try:
                start_nc_loop(client, slot, int(cid_str), titles)
            except Exception:
                pass

    # =================================================================
    # PRIMARY ACCOUNT ONLY (ACC1): 5-ACCOUNT CONTROLLER & *set_session
    # =================================================================
    if slot == "acc1":
        @client.on(events.NewMessage(outgoing=True, pattern=r"^\*set_session\s+(?:acc)?([1-5])\s+(.+)$"))
        async def cmd_set_session(event):
            if not is_self_command(event):
                return
            slot_num = event.pattern_match.group(1)
            target_slot = f"acc{slot_num}"
            new_sess = clean_session_str(event.pattern_match.group(2))

            await event.edit(f"⏳ `{target_slot}` ka session string update aur verify ho raha hai...")
            try:
                test_client = await connect_client_safe(target_slot, new_sess)
                if not test_client:
                    await event.edit(f"❌ `{target_slot}` ke liye diya gaya session string invalid ya expired hai.")
                    return

                me = await test_client.get_me()
                old_task = CLIENT_RUN_TASKS.pop(target_slot, None)
                if old_task and not old_task.done():
                    old_task.cancel()
                old_client = CLIENTS.get(target_slot)
                if old_client:
                    try:
                        await old_client.disconnect()
                    except Exception:
                        pass
                    del old_client
                    gc.collect()

                CLIENTS[target_slot] = test_client
                STATE["sessions"][target_slot] = new_sess
                STATE["enabled"][target_slot] = True
                register_handlers(test_client, target_slot)
                keep_client_alive(target_slot, test_client)
                await save_state()

                await event.edit(
                    f"✅ **{target_slot.upper()} Session Replaced & Saved!**\n"
                    f"👤 Account: `{me.first_name}` (`{me.id}`)\n"
                    f"💾 Render restart par bhi yahi session chalega."
                )
            except Exception as e:
                await event.edit(f"❌ Error: `{str(e)}`")

        @client.on(events.NewMessage(outgoing=True, pattern=r"^\*acc\s+([1-5])\s+(on|off)$"))
        async def cmd_acc_toggle(event):
            if not is_self_command(event):
                return
            num = event.pattern_match.group(1)
            mode = event.pattern_match.group(2).lower()
            target_slot = f"acc{num}"

            if mode == "off":
                if target_slot == "acc1":
                    return await event.edit("⚠️ Primary account (`acc1`) ko off nahi kiya ja sakta.")
                STATE["enabled"][target_slot] = False
                old_task = CLIENT_RUN_TASKS.pop(target_slot, None)
                if old_task and not old_task.done():
                    old_task.cancel()
                for k in list(NC_TASKS.keys()):
                    if k.startswith(f"{target_slot}_"):
                        NC_TASKS[k].cancel()
                        NC_TASKS.pop(k, None)
                old_c = CLIENTS.pop(target_slot, None)
                if old_c:
                    try:
                        await old_c.disconnect()
                    except Exception:
                        pass
                gc.collect()
                await save_state()
                await event.edit(f"🔴 `{target_slot.upper()}` turned **OFF** (RAM freed).")
            else:
                STATE["enabled"][target_slot] = True
                if target_slot in CLIENTS and CLIENTS[target_slot].is_connected():
                    await save_state()
                    return await event.edit(f"🟢 `{target_slot.upper()}` pehle se **ON** hai.")
                await event.edit(f"⏳ `{target_slot.upper()}` start ho raha hai...")
                c = await connect_client_safe(target_slot, STATE["sessions"].get(target_slot, ""))
                if c:
                    CLIENTS[target_slot] = c
                    register_handlers(c, target_slot)
                    keep_client_alive(target_slot, c)
                    await save_state()
                    await event.edit(f"🟢 `{target_slot.upper()}` turned **ON**.")
                else:
                    await event.edit(f"❌ `{target_slot.upper()}` connect nahi ho paya (session check karein).")

        @client.on(events.NewMessage(outgoing=True, pattern=r"^\*acc\s+all\s+(on|off)$"))
        async def cmd_acc_all(event):
            if not is_self_command(event):
                return
            mode = event.pattern_match.group(1).lower()
            if mode == "off":
                for s in ["acc2", "acc3", "acc4", "acc5"]:
                    STATE["enabled"][s] = False
                    old_task = CLIENT_RUN_TASKS.pop(s, None)
                    if old_task and not old_task.done():
                        old_task.cancel()
                    for k in list(NC_TASKS.keys()):
                        if k.startswith(f"{s}_"):
                            NC_TASKS[k].cancel()
                            NC_TASKS.pop(k, None)
                    old_c = CLIENTS.pop(s, None)
                    if old_c:
                        try:
                            await old_c.disconnect()
                        except Exception:
                            pass
                gc.collect()
                await save_state()
                await event.edit("🔴 Saare secondary accounts (`acc2-acc5`) **OFF** kar diye gaye.")
            else:
                await event.edit("⏳ Anti-freeze stagger ke saath saare accounts ON ho rahe hain...")
                started = []
                for s in ["acc1", "acc2", "acc3", "acc4", "acc5"]:
                    STATE["enabled"][s] = True
                    if s in CLIENTS and CLIENTS[s].is_connected():
                        started.append(s)
                        continue
                    c = await connect_client_safe(s, STATE["sessions"].get(s, ""))
                    if c:
                        CLIENTS[s] = c
                        register_handlers(c, s)
                        keep_client_alive(s, c)
                        started.append(s)
                    await asyncio.sleep(1.5)
                await save_state()
                await event.edit(f"🟢 Active Accounts: `{', '.join(started).upper()}`")

        @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:acc\s+status|accs)$"))
        async def cmd_acc_status(event):
            if not is_self_command(event):
                return
            lines = ["📱 **5-ACCOUNT CONTROLLER STATUS**"]
            for s in ["acc1", "acc2", "acc3", "acc4", "acc5"]:
                c = CLIENTS.get(s)
                is_up = bool(c and c.is_connected())
                en = STATE["enabled"].get(s, True)
                status_icon = "🟢 ON" if is_up else ("🟡 Enabled (Reconnecting)" if en else "🔴 OFF")
                lines.append(f"• **{s.upper()}**: {status_icon}")
            await event.edit("\n".join(lines))

    # =================================================================
    # LIVE CUSTOM COMMANDS (*addcmd / *delcmd / *cmds) — PER ACCOUNT
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*addcmd\s+([^|\n]+)\|(.+)$"))
    async def cmd_add_custom(event):
        if not is_self_command(event):
            return
        trig = event.pattern_match.group(1).strip().lower()
        resp_text = event.pattern_match.group(2).strip()
        if not trig or not resp_text:
            return await event.edit("❌ Format: `*addcmd *trigger | Reply message here`")

        c = ensure_acc_state(slot)
        if len(c["custom_cmds"]) >= 30 and trig not in c["custom_cmds"]:
            return await event.edit("⚠️ Maximum 30 custom commands allowed per account (RAM safety).")

        c["custom_cmds"][trig] = resp_text
        await save_state()
        await event.edit(f"✅ Custom command `{trig}` added & saved for **{slot.upper()}**!")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*delcmd\s+(\S+)$"))
    async def cmd_del_custom(event):
        if not is_self_command(event):
            return
        trig = event.pattern_match.group(1).strip().lower()
        c = ensure_acc_state(slot)
        if trig in c["custom_cmds"]:
            del c["custom_cmds"][trig]
            await save_state()
            await event.edit(f"🗑️ Custom command `{trig}` deleted from **{slot.upper()}**.")
        else:
            await event.edit(f"❌ Command `{trig}` nahi mili ({slot.upper()}).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*cmds$"))
    async def cmd_list_custom(event):
        if not is_self_command(event):
            return
        cmds = ensure_acc_state(slot)["custom_cmds"]
        if not cmds:
            return await event.edit(f"📭 Koi custom command add nahi hai [{slot.upper()}].\nUse: `*addcmd *hi | Hello!`")
        lines = [f"⚡ **Custom Commands [{slot.upper()}]:**"]
        for k, v in cmds.items():
            preview = (v[:40] + "...") if len(v) > 40 else v
            lines.append(f"• `{k}` ➔ {preview}")
        await event.edit("\n".join(lines))

    # =================================================================
    # STATUS, ALIVE, SAVE & UNIFIED HELP LIST
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:alive|ping)$"))
    async def cmd_alive(event):
        if not is_self_command(event):
            return
        uptime = int(time.time() - START_TIME)
        hrs, rem = divmod(uptime, 3600)
        mins, secs = divmod(rem, 60)
        active_count = sum(1 for c in CLIENTS.values() if c and c.is_connected())
        await event.edit(
            f"⚡ **Userbot Active [{slot.upper()}]**\n"
            f"⏱ Uptime: `{hrs}h {mins}m {secs}s`\n"
            f"👥 Connected Accounts: `{active_count}/5`\n"
            f"🔒 Account Isolation: `Strict (Per-Account)`"
        )

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*save$"))
    async def cmd_manual_save(event):
        if not is_self_command(event):
            return
        await save_state()
        await event.edit("💾 Saari per-account settings, custom commands aur sessions Saved Messages mein backup ho gayi!")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*status$"))
    async def cmd_status(event):
        if not is_self_command(event):
            return
        c = ensure_acc_state(slot)
        await event.edit(
            f"📊 **REAL-TIME DASHBOARD [{slot.upper()} ONLY]**\n"
            f"• Pin All: `{c['pin_all']}` | Pin Chats: `{len(c['pin_chats'])}`\n"
            f"• PinDel All: `{c['pindel_all']}` | PinDel Chats: `{len(c['pindel_chats'])}`\n"
            f"• Active NC Loops: `{len(c['nc_active'])}` | GC Locks: `{len(c['gc_lock'])}`\n"
            f"• Target Reply: `{len(c['target_reply_rot']) + len(c['targets_custom'])}` | Target Mute: `{len(c['target_mute'])}` | Target Lock: `{len(c['target_lock'])}`\n"
            f"• Exceptional Unmuted Users: `{len(c['unmuted_exceptions'])}`\n"
            f"• Group ReplyAll: `{len(c['replyall_chats'])}` | MuteGC: `{len(c['mutegc_chats'])}` | LockAll: `{len(c['lockall_chats'])}`\n"
            f"• DM Reply: `{len(c['dm_reply_chats'])}` | DM Mute: `{len(c['dm_mute_chats'])}` | Global MuteAll: `{c['muteall']}`\n"
            f"• React Targets: `{len(c['react_targets'])}` | React All: `{c['react_all'] or 'OFF'}` | Custom Cmds: `{len(c['custom_cmds'])}`"
        )

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*help$"))
    async def cmd_help(event):
        if not is_self_command(event):
            return
        await event.edit(
            f"📋 **USERBOT ALL COMMANDS [{slot.upper()} ISOLATED]**\n"
            "• **Accounts:** `*acc <1-5> on/off`, `*acc status`/`*accs`, `*acc all on/off`, `*set_session acc2 <str>`\n"
            "• **Custom Cmds:** `*addcmd *trig | reply`, `*delcmd *trig`, `*cmds`\n"
            "• **Pinning:** `*pin`/`*stop pin`, `*pinall`/`*stop pinall`, `*pin except`/`*stop pin except`, `*pindel`/`*pindelall`\n"
            "• **NC & GC:** `*nc`, `*nc n1|n2|n3|n4|n5`, `*nc setup`, `*stopnc`, `*gc <name>`/`*stop gc`, `*delname`/`*stop delname`\n"
            "• **Target NC:** `*target nc reply/mute/lock <@user>`, `*target delname <@user>`\n"
            "• **Targets:** `*target reply <@user>`, `*target <text>` (reply), `*target mute`, `*target lock`, `*target react <emoji>`\n"
            "• **Groups:** `*replyall`/`*stop replyall`, `*gcmsgs`, `*setgc <1-5> <msg>`, `*mutegc`, `*lockall`\n"
            "• **DMs & Mute:** `*reply`/`*stop reply`, `*dmmsgs`, `*setdm <1-5> <msg>`, `*mute`, `*unmute` (exceptional unmute), `*muteall`/`*unmuteall`, `*lock`\n"
            "• **Extra:** `*react all <emoji>`, `*spam <count> <text>`, `*stopall`, `*status`, `*alive`, `*save`\n"
            "🔒 *Har GC & Target command sirf usi account par chalegi jis account se ON ki gayi hai.*"
        )

    # =================================================================
    # MESSAGE PINNING & PIN SERVICE DELETE (STRICTLY THIS SLOT)
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*pinall$"))
    async def cmd_pinall(event):
        if not is_self_command(event):
            return
        ensure_acc_state(slot)["pin_all"] = True
        await save_state()
        await event.edit(f"📌 **Global PinAll ON** (`{slot}`)")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+pinall|unpinall)$"))
    async def cmd_stop_pinall(event):
        if not is_self_command(event):
            return
        ensure_acc_state(slot)["pin_all"] = False
        await save_state()
        await event.edit(f"📌 **Global PinAll OFF** (`{slot}`)")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*pin\s+except(?:\s+(.+))?$"))
    async def cmd_pin_except(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) not in c["pin_except"]:
            c["pin_except"].append(str(cid))
        await save_state()
        await event.edit(f"📌 Chat `{cid}` exempted from PinAll (`{slot}`).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+pin\s+except(?:\s+(.+))?$"))
    async def cmd_stop_pin_except(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) in c["pin_except"]:
            c["pin_except"].remove(str(cid))
        await save_state()
        await event.edit(f"📌 Chat `{cid}` removed from PinAll exceptions (`{slot}`).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*pin(?:\s+on|\s+(.+))?$"))
    async def cmd_pin_on(event):
        if not is_self_command(event):
            return
        arg = (event.pattern_match.group(1) or "").strip()
        if arg.lower() in ["except", "all"]:
            return
        c = ensure_acc_state(slot)
        if not arg:
            cid = str(event.chat_id)
            if cid not in c["pin_chats"]:
                c["pin_chats"].append(cid)
            await save_state()
            return await event.edit(f"📌 Auto-pin **ON** in this chat (`{slot}`).")

        added = []
        for tok in arg.split():
            cid, _ = await resolve_target_chat(client, event, tok)
            if str(cid) not in c["pin_chats"]:
                c["pin_chats"].append(str(cid))
            added.append(str(cid))
        await save_state()
        await event.edit(f"📌 Auto-pin **ON** for: `{', '.join(added)}` (`{slot}`).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+pin|unpin|pin\s+off)(?:\s+(.+))?$"))
    async def cmd_pin_off(event):
        if not is_self_command(event):
            return
        arg = (event.pattern_match.group(1) or "").strip()
        if arg.lower().startswith("except"):
            return
        c = ensure_acc_state(slot)
        if not arg:
            cid = str(event.chat_id)
            if cid in c["pin_chats"]:
                c["pin_chats"].remove(cid)
            await save_state()
            return await event.edit(f"📌 Auto-pin **OFF** in this chat (`{slot}`).")

        for tok in arg.split():
            cid, _ = await resolve_target_chat(client, event, tok)
            if str(cid) in c["pin_chats"]:
                c["pin_chats"].remove(str(cid))
        await save_state()
        await event.edit(f"📌 Auto-pin **OFF** for specified chats (`{slot}`).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*pindelall$"))
    async def cmd_pindelall(event):
        if not is_self_command(event):
            return
        ensure_acc_state(slot)["pindel_all"] = True
        await save_state()
        await event.edit(f"🧹 **Global Pin Service Delete ON** (`{slot}`)")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+pindelall$"))
    async def cmd_stop_pindelall(event):
        if not is_self_command(event):
            return
        ensure_acc_state(slot)["pindel_all"] = False
        await save_state()
        await event.edit(f"🧹 **Global Pin Service Delete OFF** (`{slot}`)")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*pindel(?:\s+on|\s+(.+))?$"))
    async def cmd_pindel_on(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) not in c["pindel_chats"]:
            c["pindel_chats"].append(str(cid))
        await save_state()
        await event.edit(f"🧹 Pin notification delete **ON** for `{cid}` (`{slot}`).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+pindel|pindel\s+off)(?:\s+(.+))?$"))
    async def cmd_pindel_off(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) in c["pindel_chats"]:
            c["pindel_chats"].remove(str(cid))
        await save_state()
        await event.edit(f"🧹 Pin notification delete **OFF** for `{cid}` (`{slot}`).")

    # =================================================================
    # CONTINUOUS TITLE CHANGER (NC) + SETUP WIZARD + GC LOCK + DELNAME
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*nc\s+setup(?:\s+(.+))?$"))
    async def cmd_nc_setup(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        NC_WIZARD[f"{slot}_{event.chat_id}"] = {"step": 1, "titles": [], "target_cid": cid}
        await event.edit(f"🧙‍♂️ **NC Setup Wizard (`{cid}` - {slot})**\nSend **Title 1 of 5** in this chat:")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*nc(?:\s+(.+))?$"))
    async def cmd_nc_start(event):
        if not is_self_command(event):
            return
        raw_arg = (event.pattern_match.group(1) or "").strip()
        if raw_arg.lower().startswith("setup"):
            return
        cid, clean_arg = await resolve_target_chat(client, event, raw_arg)
        c = ensure_acc_state(slot)

        if clean_arg:
            sep = "|" if "|" in clean_arg else ","
            titles = [t.strip() for t in clean_arg.split(sep) if t.strip()][:5]
            if titles:
                c["nc_titles"] = titles
        else:
            titles = c.get("nc_titles") or list(DEFAULT_NC_TITLES)

        c["nc_active"][str(cid)] = titles
        start_nc_loop(client, slot, cid, titles)
        await save_state()
        await event.edit(f"🔄 **NC Loop Started** on `{cid}` (`{len(titles)}` titles) [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stopnc|stop\s+nc|unnc)(?:\s+(.+))?$"))
    async def cmd_nc_stop(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        c["nc_active"].pop(str(cid), None)
        stop_nc_loop(slot, cid)
        await save_state()
        await event.edit(f"🛑 **NC Loop Stopped** on `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*gc\s+(.+)$"))
    async def cmd_gc_lock(event):
        if not is_self_command(event):
            return
        cid, title = await resolve_target_chat(client, event, event.pattern_match.group(1))
        if not title:
            return
        c = ensure_acc_state(slot)
        c["gc_lock"][str(cid)] = title
        await set_chat_title_safe(client, cid, title)
        await save_state()
        await event.edit(f"🔒 GC name locked to `{title}` on `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+gc(?:\s+(.+))?$"))
    async def cmd_stop_gc(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        ensure_acc_state(slot)["gc_lock"].pop(str(cid), None)
        await save_state()
        await event.edit(f"🔓 GC lock removed on `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*delname(?:\s+(.+))?$"))
    async def cmd_delname(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) not in c["delname_chats"]:
            c["delname_chats"].append(str(cid))
        await save_state()
        await event.edit(f"🧹 Auto-delete group name change messages **ON** for `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+delname(?:\s+(.+))?$"))
    async def cmd_stop_delname(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) in c["delname_chats"]:
            c["delname_chats"].remove(str(cid))
        await save_state()
        await event.edit(f"🧹 Auto-delete group name change messages **OFF** for `{cid}` [{slot}].")

    # =================================================================
    # TARGET NC ALERTS, LOCK, DELNAME & TARGET MESSAGES (STRICTLY THIS SLOT)
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+nc\s+(reply|mute|lock)(?:\s+(.+))?$"))
    async def cmd_target_nc(event):
        if not is_self_command(event):
            return
        mode = event.pattern_match.group(1).lower()
        uid = await resolve_target_user(client, event, event.pattern_match.group(2) or "")
        if not uid:
            return await event.edit("❌ Reply karein ya `<@user/ID>` dein.")
        c = ensure_acc_state(slot)
        key = f"target_nc_{mode}"
        if uid not in c[key]:
            c[key].append(uid)
        if mode in ["mute", "lock"] and uid in c["unmuted_exceptions"]:
            c["unmuted_exceptions"].remove(uid)
        await save_state()
        await event.edit(f"🎯 Target NC **{mode.upper()}** set for `{uid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target\s+nc\s+(reply|mute|lock)(?:\s+(.+))?$"))
    async def cmd_stop_target_nc(event):
        if not is_self_command(event):
            return
        mode = event.pattern_match.group(1).lower()
        uid = await resolve_target_user(client, event, event.pattern_match.group(2) or "")
        c = ensure_acc_state(slot)
        key = f"target_nc_{mode}"
        if uid and uid in c[key]:
            c[key].remove(uid)
        elif not uid:
            c[key].clear()
        await save_state()
        await event.edit(f"🛑 Target NC **{mode.upper()}** stopped [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+delname(?:\s+(.+))?$"))
    async def cmd_target_delname(event):
        if not is_self_command(event):
            return
        uid = await resolve_target_user(client, event, event.pattern_match.group(1) or "")
        if not uid:
            return await event.edit("❌ Reply karein ya `<@user/ID>` dein.")
        c = ensure_acc_state(slot)
        if uid not in c["target_delname"]:
            c["target_delname"].append(uid)
        await save_state()
        await event.edit(f"🎯 Target delname set for `{uid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target\s+delname(?:\s+(.+))?$"))
    async def cmd_stop_target_delname(event):
        if not is_self_command(event):
            return
        uid = await resolve_target_user(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if uid and uid in c["target_delname"]:
            c["target_delname"].remove(uid)
        elif not uid:
            c["target_delname"].clear()
        await save_state()
        await event.edit(f"🛑 Target delname stopped [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+reply(?:\s+(.+))?$"))
    async def cmd_target_reply_rot(event):
        if not is_self_command(event):
            return
        uid = await resolve_target_user(client, event, event.pattern_match.group(1) or "")
        if not uid:
            return await event.edit("❌ Reply karein ya `<@user/ID>` dein.")
        c = ensure_acc_state(slot)
        if uid not in c["target_reply_rot"]:
            c["target_reply_rot"].append(uid)
        await save_state()
        await event.edit(f"🎯 Target 5-slot rotating reply set for `{uid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target\s+reply(?:\s+(.+))?$"))
    async def cmd_stop_target_reply_rot(event):
        if not is_self_command(event):
            return
        uid = await resolve_target_user(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if uid and uid in c["target_reply_rot"]:
            c["target_reply_rot"].remove(uid)
        elif not uid:
            c["target_reply_rot"].clear()
        await save_state()
        await event.edit(f"🛑 Target rotating reply stopped [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+mute(?:\s+(.+))?$"))
    async def cmd_target_mute(event):
        if not is_self_command(event):
            return
        uid = await resolve_target_user(client, event, event.pattern_match.group(1) or "")
        if not uid:
            return await event.edit("❌ Reply karein ya `<@user/ID>` dein.")
        c = ensure_acc_state(slot)
        if uid not in c["target_mute"]:
            c["target_mute"].append(uid)
        if uid in c["unmuted_exceptions"]:
            c["unmuted_exceptions"].remove(uid)
        await save_state()
        await event.edit(f"🔇 Target mute set for `{uid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target\s+mute(?:\s+(.+))?$"))
    async def cmd_stop_target_mute(event):
        if not is_self_command(event):
            return
        uid = await resolve_target_user(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if uid and uid in c["target_mute"]:
            c["target_mute"].remove(uid)
        elif not uid:
            c["target_mute"].clear()
        await save_state()
        await event.edit(f"🔊 Target mute stopped [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+lock(?:\s+(.+))?$"))
    async def cmd_target_lock(event):
        if not is_self_command(event):
            return
        uid = await resolve_target_user(client, event, event.pattern_match.group(1) or "")
        if not uid:
            return await event.edit("❌ Reply karein ya `<@user/ID>` dein.")
        c = ensure_acc_state(slot)
        if uid not in c["target_lock"]:
            c["target_lock"].append(uid)
        if uid in c["unmuted_exceptions"]:
            c["unmuted_exceptions"].remove(uid)
        await save_state()
        await event.edit(f"🔒 Target lockdown set for `{uid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target\s+lock(?:\s+(.+))?$"))
    async def cmd_stop_target_lock(event):
        if not is_self_command(event):
            return
        uid = await resolve_target_user(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if uid and uid in c["target_lock"]:
            c["target_lock"].remove(uid)
        elif not uid:
            c["target_lock"].clear()
        await save_state()
        await event.edit(f"🔓 Target lockdown stopped [{slot}].")

    # Command List 2: *target <custom_text> (reply) & *stop target
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+(?!(?:nc|delname|reply|mute|lock|react)\b)(.+)$"))
    async def cmd_target_custom_text(event):
        if not is_self_command(event):
            return
        if not event.is_reply:
            return await event.edit("❌ User ke message par reply karke `*target <reply_text>` likhein.")
        reply_text = event.pattern_match.group(1).strip()
        rep = await event.get_reply_message()
        if not rep or not rep.sender_id:
            return
        c = ensure_acc_state(slot)
        c["targets_custom"][str(rep.sender_id)] = reply_text
        await save_state()
        await event.edit(f"🎯 Custom auto-reply set for `{rep.sender_id}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target$"))
    async def cmd_stop_target_custom(event):
        if not is_self_command(event):
            return
        c = ensure_acc_state(slot)
        if event.is_reply:
            rep = await event.get_reply_message()
            uid = str(rep.sender_id) if rep else ""
            c["targets_custom"].pop(uid, None)
            if uid in c["target_reply_rot"]:
                c["target_reply_rot"].remove(uid)
            await save_state()
            return await event.edit(f"🛑 Target removed for `{uid}` [{slot}].")
        c["targets_custom"].clear()
        c["target_reply_rot"].clear()
        await save_state()
        await event.edit(f"🛑 All targets cleared [{slot}].")

    # =================================================================
    # AUTO-REACT (STRICTLY THIS SLOT — WORKS FROM ANY CHAT / UNJOINED)
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+react\s+(\S+)(?:\s+(.+))?$"))
    async def cmd_target_react(event):
        if not is_self_command(event):
            return
        emoji = event.pattern_match.group(1).strip()
        remote_arg = (event.pattern_match.group(2) or "").strip()
        c = ensure_acc_state(slot)

        if event.is_reply:
            rep = await event.get_reply_message()
            key = str(rep.sender_id or event.chat_id)
        elif remote_arg:
            cid, _ = await resolve_target_chat(client, event, remote_arg)
            key = str(cid)
        else:
            key = str(event.chat_id)

        c["react_targets"][key] = emoji
        await save_state()
        await event.edit(f"⚡ Auto-react `{emoji}` set on `{key}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target\s+react(?:\s+(.+))?$"))
    async def cmd_stop_target_react(event):
        if not is_self_command(event):
            return
        remote_arg = (event.pattern_match.group(1) or "").strip()
        c = ensure_acc_state(slot)
        if event.is_reply:
            rep = await event.get_reply_message()
            key = str(rep.sender_id or event.chat_id)
            c["react_targets"].pop(key, None)
        elif remote_arg:
            cid, _ = await resolve_target_chat(client, event, remote_arg)
            c["react_targets"].pop(str(cid), None)
        else:
            c["react_targets"].pop(str(event.chat_id), None)
        await save_state()
        await event.edit(f"🛑 Target react stopped [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*react\s+all\s+(\S+)(?:\s+(.+))?$"))
    async def cmd_react_all(event):
        if not is_self_command(event):
            return
        emoji = event.pattern_match.group(1).strip()
        remote_arg = (event.pattern_match.group(2) or "").strip()
        c = ensure_acc_state(slot)
        if remote_arg:
            cid, _ = await resolve_target_chat(client, event, remote_arg)
            c["react_all_chats"][str(cid)] = emoji
            await save_state()
            return await event.edit(f"🔥 React-All `{emoji}` ON for `{cid}` [{slot}].")

        c["react_all"] = emoji
        await save_state()
        await event.edit(f"🔥 Global React-All `{emoji}` ON [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+all\s+react(?:\s+(.+))?$"))
    async def cmd_stop_react_all(event):
        if not is_self_command(event):
            return
        remote_arg = (event.pattern_match.group(1) or "").strip()
        c = ensure_acc_state(slot)
        if remote_arg:
            cid, _ = await resolve_target_chat(client, event, remote_arg)
            c["react_all_chats"].pop(str(cid), None)
            await save_state()
            return await event.edit(f"🛑 React-All OFF for `{cid}` [{slot}].")

        c["react_all"] = ""
        c["react_all_chats"].clear()
        await save_state()
        await event.edit(f"🛑 Global React-All OFF [{slot}].")

    # =================================================================
    # GROUP COMMANDS (STRICTLY THIS SLOT)
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*replyall(?:\s+(.+))?$"))
    async def cmd_replyall(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) not in c["replyall_chats"]:
            c["replyall_chats"].append(str(cid))
        await save_state()
        await event.edit(f"👥 Group 5-slot rotating `*replyall` **ON** in `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+replyall|unreplyall)(?:\s+(.+))?$"))
    async def cmd_stop_replyall(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) in c["replyall_chats"]:
            c["replyall_chats"].remove(str(cid))
        await save_state()
        await event.edit(f"👥 Group `*replyall` **OFF** in `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*gcmsgs$"))
    async def cmd_gcmsgs(event):
        if not is_self_command(event):
            return
        msgs = ensure_acc_state(slot)["gc_msgs"]
        lines = [f"👥 **Group Auto-Replies [{slot.upper()}]:**"]
        for i, m in enumerate(msgs, 1):
            lines.append(f"`{i}.` {m}")
        await event.edit("\n".join(lines))

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*setgc\s+([1-5])\s+(.+)$"))
    async def cmd_setgc(event):
        if not is_self_command(event):
            return
        idx = int(event.pattern_match.group(1)) - 1
        text = event.pattern_match.group(2).strip()
        ensure_acc_state(slot)["gc_msgs"][idx] = text
        await save_state()
        await event.edit(f"✅ Group slot `{idx + 1}` updated [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*mutegc(?:\s+(.+))?$"))
    async def cmd_mutegc(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) not in c["mutegc_chats"]:
            c["mutegc_chats"].append(str(cid))
        await save_state()
        await event.edit(f"🔇 `*mutegc` **ON** in `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+mutegc|unmutegc)(?:\s+(.+))?$"))
    async def cmd_stop_mutegc(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) in c["mutegc_chats"]:
            c["mutegc_chats"].remove(str(cid))
        await save_state()
        await event.edit(f"🔊 `*mutegc` **OFF** in `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*lockall(?:\s+(.+))?$"))
    async def cmd_lockall(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) not in c["lockall_chats"]:
            c["lockall_chats"].append(str(cid))
        await save_state()
        await event.edit(f"🔒 Full Group Lockdown (`*lockall`) **ON** in `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+lockall|unlockall)(?:\s+(.+))?$"))
    async def cmd_stop_lockall(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) in c["lockall_chats"]:
            c["lockall_chats"].remove(str(cid))
        await save_state()
        await event.edit(f"🔓 `*lockall` **OFF** in `{cid}` [{slot}].")

    # =================================================================
    # DM COMMANDS & EXCEPTIONAL UNMUTE (STRICTLY THIS SLOT)
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*reply(?:\s+(.+))?$"))
    async def cmd_dm_reply(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) not in c["dm_reply_chats"]:
            c["dm_reply_chats"].append(str(cid))
        await save_state()
        await event.edit(f"💬 DM 5-slot rotating `*reply` **ON** in `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+reply|unreply)(?:\s+(.+))?$"))
    async def cmd_stop_dm_reply(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) in c["dm_reply_chats"]:
            c["dm_reply_chats"].remove(str(cid))
        await save_state()
        await event.edit(f"💬 DM `*reply` **OFF** in `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*dmmsgs$"))
    async def cmd_dmmsgs(event):
        if not is_self_command(event):
            return
        msgs = ensure_acc_state(slot)["dm_msgs"]
        lines = [f"💬 **DM Auto-Replies [{slot.upper()}]:**"]
        for i, m in enumerate(msgs, 1):
            lines.append(f"`{i}.` {m}")
        await event.edit("\n".join(lines))

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*setdm\s+([1-5])\s+(.+)$"))
    async def cmd_setdm(event):
        if not is_self_command(event):
            return
        idx = int(event.pattern_match.group(1)) - 1
        text = event.pattern_match.group(2).strip()
        ensure_acc_state(slot)["dm_msgs"][idx] = text
        await save_state()
        await event.edit(f"✅ DM slot `{idx + 1}` updated [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*mute(?:\s+(.+))?$"))
    async def cmd_mute(event):
        if not is_self_command(event):
            return
        c = ensure_acc_state(slot)
        arg = (event.pattern_match.group(1) or "").strip()

        if event.is_reply:
            rep = await event.get_reply_message()
            if rep and rep.sender_id:
                uid = str(rep.sender_id)
                if uid not in c["target_mute"]:
                    c["target_mute"].append(uid)
                if uid in c["unmuted_exceptions"]:
                    c["unmuted_exceptions"].remove(uid)
                await save_state()
                return await event.edit(f"🔇 User `{uid}` muted [{slot}].")

        if arg:
            uid = await resolve_target_user(client, event, arg)
            if uid and not uid.startswith("-"):
                if uid not in c["target_mute"]:
                    c["target_mute"].append(uid)
                if uid in c["unmuted_exceptions"]:
                    c["unmuted_exceptions"].remove(uid)
                await save_state()
                return await event.edit(f"🔇 User `{uid}` muted [{slot}].")

        cid, _ = await resolve_target_chat(client, event, arg)
        cid_s = str(cid)
        if cid_s not in c["dm_mute_chats"]:
            c["dm_mute_chats"].append(cid_s)
        if cid_s in c["unmuted_exceptions"]:
            c["unmuted_exceptions"].remove(cid_s)
        await save_state()
        await event.edit(f"🔇 Chat/DM `{cid}` muted [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+mute|unmute)(?:\s+(.+))?$"))
    async def cmd_unmute(event):
        if not is_self_command(event):
            return
        c = ensure_acc_state(slot)
        arg = (event.pattern_match.group(1) or "").strip()

        def _apply_exceptional_unmute(target_id_str: str):
            for lst in ["target_mute", "target_lock", "target_nc_mute", "target_nc_lock", "dm_mute_chats", "dm_lock_chats"]:
                if target_id_str in c[lst]:
                    c[lst].remove(target_id_str)
            if target_id_str not in c["unmuted_exceptions"]:
                c["unmuted_exceptions"].append(target_id_str)

        if event.is_reply:
            rep = await event.get_reply_message()
            if rep and rep.sender_id:
                uid = str(rep.sender_id)
                _apply_exceptional_unmute(uid)
                await save_state()
                return await event.edit(f"🔊 **Exceptional Unmute ON** for user `{uid}` [{slot}].")

        if arg:
            uid = await resolve_target_user(client, event, arg)
            if uid:
                _apply_exceptional_unmute(uid)
                await save_state()
                return await event.edit(f"🔊 **Exceptional Unmute ON** for `{uid}` [{slot}].")

        cid_s = str(event.chat_id)
        _apply_exceptional_unmute(cid_s)
        await save_state()
        await event.edit(f"🔊 **Exceptional Unmute ON** for this DM/Chat (`{cid_s}`) [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*muteall$"))
    async def cmd_muteall(event):
        if not is_self_command(event):
            return
        ensure_acc_state(slot)["muteall"] = True
        await save_state()
        await event.edit(f"🔇 **Global MuteAll ON** [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+muteall|unmuteall)$"))
    async def cmd_unmuteall(event):
        if not is_self_command(event):
            return
        c = ensure_acc_state(slot)
        c["muteall"] = False
        c["unmuted_exceptions"].clear()
        await save_state()
        await event.edit(f"🔊 **Global MuteAll OFF** [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*lock(?:\s+(.+))?$"))
    async def cmd_dm_lock(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) not in c["dm_lock_chats"]:
            c["dm_lock_chats"].append(str(cid))
        await save_state()
        await event.edit(f"🔒 DM `{cid}` locked [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stop\s+lock|unlock)(?:\s+(.+))?$"))
    async def cmd_stop_dm_lock(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        c = ensure_acc_state(slot)
        if str(cid) in c["dm_lock_chats"]:
            c["dm_lock_chats"].remove(str(cid))
        await save_state()
        await event.edit(f"🔓 DM `{cid}` unlocked [{slot}].")

    # =================================================================
    # SPAM & EMERGENCY *STOPALL (STRICTLY THIS SLOT)
    # =================================================================
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*spam\s+(\d+)\s+(.+)$"))
    async def cmd_spam(event):
        if not is_self_command(event):
            return
        count = min(int(event.pattern_match.group(1)), 200)
        cid, text = await resolve_target_chat(client, event, event.pattern_match.group(2))
        if not text:
            return
        try:
            await event.delete()
        except Exception:
            pass

        task_key = f"{slot}_{cid}"
        if task_key in SPAM_TASKS and not SPAM_TASKS[task_key].done():
            SPAM_TASKS[task_key].cancel()

        async def _spam_worker():
            for _ in range(count):
                try:
                    await client.send_message(cid, text)
                    await asyncio.sleep(0.6)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds + 1)
                except asyncio.CancelledError:
                    break
                except Exception:
                    break

        SPAM_TASKS[task_key] = asyncio.create_task(_spam_worker())

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+spam(?:\s+(.+))?$"))
    async def cmd_stop_spam(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        task_key = f"{slot}_{cid}"
        if task_key in SPAM_TASKS and not SPAM_TASKS[task_key].done():
            SPAM_TASKS[task_key].cancel()
        await event.edit(f"🛑 Spam stopped on `{cid}` [{slot}].")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(?:stopall|stop\s+all)(?:\s+(.+))?$"))
    async def cmd_emergency_stopall(event):
        if not is_self_command(event):
            return
        cid, _ = await resolve_target_chat(client, event, event.pattern_match.group(1) or "")
        cid_s = str(cid)
        c = ensure_acc_state(slot)

        stop_nc_loop(slot, cid)
        c["nc_active"].pop(cid_s, None)
        c["gc_lock"].pop(cid_s, None)
        for lst_key in ["pin_chats", "pindel_chats", "delname_chats", "replyall_chats",
                        "mutegc_chats", "lockall_chats", "dm_reply_chats", "dm_mute_chats", "dm_lock_chats"]:
            if cid_s in c[lst_key]:
                c[lst_key].remove(cid_s)
        c["react_all_chats"].pop(cid_s, None)
        c["react_targets"].pop(cid_s, None)

        task_key = f"{slot}_{cid}"
        if task_key in SPAM_TASKS and not SPAM_TASKS[task_key].done():
            SPAM_TASKS[task_key].cancel()

        await save_state()
        await event.edit(f"🛑 **EMERGENCY STOPALL EXECUTED** on `{cid}` [{slot}].")

    # =================================================================
    # OUTGOING LISTENER (CUSTOM COMMANDS + AUTO-PIN + NC WIZARD)
    # =================================================================
    @client.on(events.NewMessage(outgoing=True))
    async def on_outgoing(event):
        if not is_self_command(event):
            return
        text = (event.raw_text or "").strip()
        cid_s = str(event.chat_id)
        c = ensure_acc_state(slot)

        # 1. NC Interactive Setup Wizard capture
        wiz_key = f"{slot}_{event.chat_id}"
        if wiz_key in NC_WIZARD and not text.startswith("*"):
            wiz = NC_WIZARD[wiz_key]
            wiz["titles"].append(text)
            if wiz["step"] < 5:
                wiz["step"] += 1
                await event.reply(f"✅ Saved! Now send **Title {wiz['step']} of 5** [{slot}]:")
            else:
                target_cid = wiz["target_cid"]
                titles = wiz["titles"]
                del NC_WIZARD[wiz_key]
                c["nc_titles"] = titles
                c["nc_active"][str(target_cid)] = titles
                start_nc_loop(client, slot, target_cid, titles)
                await save_state()
                await event.reply(f"🚀 **NC Setup Complete & Started** on `{target_cid}` [{slot}]!")
            return

        # 2. Live Custom Commands Execution (*addcmd triggers for this slot)
        if text:
            parts = text.split(maxsplit=1)
            trig = parts[0].lower()
            if trig in c["custom_cmds"]:
                remote_arg = parts[1].strip() if len(parts) > 1 else ""
                target_cid, _ = await resolve_target_chat(client, event, remote_arg)
                reply_payload = c["custom_cmds"][trig]
                if target_cid != event.chat_id:
                    await client.send_message(target_cid, reply_payload)
                    await event.edit(f"✅ Sent `{trig}` to `{target_cid}` [{slot}].")
                else:
                    await event.edit(reply_payload)
                return

        # 3. Auto-Pin Own Sent Messages
        if text.startswith("*"):
            return
        should_pin = (cid_s in c["pin_chats"]) or (c["pin_all"] and cid_s not in c["pin_except"])
        if should_pin:
            try:
                await event.pin(notify=False)
            except Exception:
                pass

    # =================================================================
    # CHAT ACTION LISTENER (STRICTLY THIS SLOT'S RULES ONLY)
    # =================================================================
    @client.on(events.ChatAction())
    async def on_chat_action(event):
        c = ensure_acc_state(slot)
        cid_s = str(event.chat_id)
        actor_id = str(event.user_id) if event.user_id else ""

        if event.user_pinned or getattr(event.action_message, "action", None).__class__.__name__ == "MessageActionPinMessage":
            if c["pindel_all"] or cid_s in c["pindel_chats"]:
                try:
                    await event.delete()
                except Exception:
                    pass

        if event.new_title:
            if cid_s in c["delname_chats"] or (actor_id and actor_id in c["target_delname"]):
                try:
                    await event.delete()
                except Exception:
                    pass

            locked_title = c["gc_lock"].get(cid_s)
            if locked_title and event.new_title != locked_title:
                await set_chat_title_safe(client, event.chat_id, locked_title)

    # =================================================================
    # INCOMING MESSAGE PROCESSOR (STRICTLY THIS SLOT'S STATE ONLY)
    # =================================================================
    @client.on(events.NewMessage(incoming=True))
    async def on_incoming(event):
        if event.out:
            return
        sender_id = event.sender_id
        if my_uid and sender_id == my_uid:
            return

        c = ensure_acc_state(slot)
        uid_s = str(sender_id) if sender_id else ""
        cid_s = str(event.chat_id)
        is_group = event.is_group or event.is_channel
        is_private = event.is_private

        is_own_bot = sender_id in OWN_USER_IDS
        is_exceptional_unmuted = (uid_s in c["unmuted_exceptions"]) or (cid_s in c["unmuted_exceptions"])

        # 1. Mute Rules (Checked ONLY against THIS slot's state)
        if not is_own_bot and not is_exceptional_unmuted:
            if (
                c["muteall"]
                or (uid_s and uid_s in c["target_mute"])
                or (uid_s and uid_s in c["target_lock"])
                or (uid_s and uid_s in c["target_nc_mute"])
                or (uid_s and uid_s in c["target_nc_lock"])
                or (is_group and (cid_s in c["mutegc_chats"] or cid_s in c["lockall_chats"]))
                or (is_private and (cid_s in c["dm_mute_chats"] or cid_s in c["dm_lock_chats"]))
            ):
                try:
                    await event.delete()
                    return
                except Exception:
                    pass

        # 2. Target NC Reply Callout
        if uid_s and uid_s in c["target_nc_reply"]:
            try:
                sender = await event.get_sender()
                txt = next_rotating_reply(slot, f"nc_{uid_s}", c["nc_titles"], sender)
                await event.reply(txt)
            except Exception:
                pass

        # 3. Target Custom Text Reply & Target 5-Slot Rotating Reply
        if uid_s and uid_s in c["targets_custom"]:
            try:
                await event.reply(c["targets_custom"][uid_s])
            except FloodWaitError as fw:
                await asyncio.sleep(fw.seconds)
            except Exception:
                pass
        elif uid_s and uid_s in c["target_reply_rot"]:
            try:
                sender = await event.get_sender()
                pool = c["gc_msgs"] if is_group else c["dm_msgs"]
                txt = next_rotating_reply(slot, f"trot_{uid_s}", pool, sender)
                await event.reply(txt)
            except Exception:
                pass

        # 4. Group *replyall
        if is_group and cid_s in c["replyall_chats"] and not is_own_bot:
            try:
                sender = await event.get_sender()
                txt = next_rotating_reply(slot, f"gc_{cid_s}", c["gc_msgs"], sender)
                await event.reply(txt)
            except Exception:
                pass

        # 5. DM *reply
        if is_private and cid_s in c["dm_reply_chats"] and not is_own_bot:
            try:
                sender = await event.get_sender()
                txt = next_rotating_reply(slot, f"dm_{cid_s}", c["dm_msgs"], sender)
                await event.reply(txt)
            except Exception:
                pass

        # 6. Auto-React (Supports unjoined channels & groups)
        emoji = (
            c["react_targets"].get(uid_s)
            or c["react_targets"].get(cid_s)
            or c["react_all_chats"].get(cid_s)
            or c["react_all"]
        )
        if emoji:
            try:
                peer = event.input_chat if event.input_chat else event.chat_id
                await client(functions.messages.SendReactionRequest(
                    peer=peer,
                    msg_id=event.id,
                    reaction=[types.ReactionEmoji(emoticon=emoji)]
                ))
            except Exception:
                pass


# =====================================================================
# 6. WATCHDOG & SAFE MEMORY CLEANUP (PREVENTS 5-MIN SILENT FREEZE)
# =====================================================================

async def connection_watchdog_loop():
    """Har 30 second mein check karta hai ki sabhi enabled accounts connected rahein aur updates receive karein."""
    while True:
        await asyncio.sleep(30)
        for slot in ["acc1", "acc2", "acc3", "acc4", "acc5"]:
            if not STATE["enabled"].get(slot, True):
                continue
            client = CLIENTS.get(slot)
            if client is None:
                sess = clean_session_str(STATE["sessions"].get(slot, ""))
                if sess:
                    new_c = await connect_client_safe(slot, sess)
                    if new_c:
                        CLIENTS[slot] = new_c
                        register_handlers(new_c, slot)
                        keep_client_alive(slot, new_c)
                        print(f"🔄 Watchdog reconnected {slot}!", flush=True)
            elif not client.is_connected():
                try:
                    await client.connect()
                    await client.catch_up()
                    keep_client_alive(slot, client)
                    print(f"🔄 Watchdog restored socket for {slot}!", flush=True)
                except Exception:
                    pass


async def ram_cleaner_loop():
    """Safe RAM garbage collection without wiping active Telethon update states."""
    while True:
        await asyncio.sleep(600)
        if len(ROTATION_IDX) > 200:
            ROTATION_IDX.clear()
        gc.collect()


# =====================================================================
# 7. MAIN BOOTSTRAP
# =====================================================================

async def boot_accounts():
    await asyncio.sleep(1.5)

    acc1_sess = clean_session_str(STATE["sessions"].get("acc1", ""))
    if acc1_sess:
        try:
            c1 = await connect_client_safe("acc1", acc1_sess)
            if c1:
                CLIENTS["acc1"] = c1
                print("✅ Primary account (acc1) connected!", flush=True)

                await load_state()

                restored_acc1 = clean_session_str(STATE["sessions"].get("acc1", ""))
                if restored_acc1 and restored_acc1 != acc1_sess:
                    new_c1 = await connect_client_safe("acc1", restored_acc1)
                    if new_c1:
                        await c1.disconnect()
                        CLIENTS["acc1"] = new_c1
                        c1 = new_c1
                        print("✅ Primary account (acc1) restored from Saved Messages!", flush=True)

                register_handlers(c1, "acc1")
                keep_client_alive("acc1", c1)
        except BaseException as e:
            print(f"❌ Primary account (acc1) error: {e}", flush=True)

    for slot in ["acc2", "acc3", "acc4", "acc5"]:
        if not STATE["enabled"].get(slot, True):
            print(f"⏸️ {slot} disabled in saved state, skipping.", flush=True)
            continue
        sess = clean_session_str(STATE["sessions"].get(slot, ""))
        if not sess:
            continue
        try:
            client = await connect_client_safe(slot, sess)
            if client:
                CLIENTS[slot] = client
                register_handlers(client, slot)
                keep_client_alive(slot, client)
                print(f"✅ {slot} connected!", flush=True)
            await asyncio.sleep(1.2)
        except BaseException as e:
            print(f"❌ {slot} start failed: {e}", flush=True)

    print("🚀 Unified 5.py Userbot ready! Persistent MTProto loop & Watchdog active.", flush=True)


async def main():
    asyncio.create_task(boot_accounts())
    asyncio.create_task(connection_watchdog_loop())
    asyncio.create_task(ram_cleaner_loop())

    while True:
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            await asyncio.sleep(5)
        except BaseException:
            await asyncio.sleep(5)


if __name__ == "__main__":
    start_web_server_thread()
    while True:
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(main())
        except KeyboardInterrupt:
            break
        except BaseException as err:
            print(f"⚠️ Loop recovered from error: {err}", flush=True)
            time.sleep(3)
