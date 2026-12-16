import asyncio
import gc
import json
import logging
import os
import re
import signal
import sys
import time
from telethon import TelegramClient, events, errors, functions, types, utils
from telethon.sessions import StringSession
from telethon.tl.types import (
    MessageMediaWebPage,
    MessageMediaEmpty,
    MessageMediaUnsupported,
    Channel,
    Chat,
    User,
    PeerChannel,
    PeerChat,
    PeerUser,
    MessageActionChatEditTitle,
    MessageActionPinMessage
)
from telethon.tl.functions.channels import EditTitleRequest
from telethon.tl.functions.messages import EditChatTitleRequest

# =====================================================================
# 5 ACCOUNTS CONFIGURATION (API CREDENTIALS & PRE-LOADED SESSIONS)
# =====================================================================
DEFAULT_ACCOUNTS = [
    {
        "id": 1,
        "name": "First Account",
        "api_id": 33248589,
        "api_hash": "cb94a9acfa11e9aaf1195610f4144e65",
        "phone": "+916209065785",
        "session": "1BVtsOLwBu7MlAul6aus_Dqc-NYeZYb5HzuH4U3tv9BLx7niAQUkiEA4FegpUXFkVyJvWHIChOHyDNhyXnBgqUIHhNXUOH1Q8dhUNBZ3B1eUXCg4AJUG0JwYLC0u0r_zDDbeth-vC3AdTdsincSJKSv9PMvYlTgoAyLlCFfSkhUxZ0Ng6tgmdz0hRhfVBDMrJAOn7rzeC6hTwIiVQNMMI10uYk-6fzqDdpLqAbWRlyFd7fYIZhquSTbXsDN0AFHOVSF3mv0Hh8qDw1be4-Y6Wh4e7d0ZemA9I2P1u4Hq8uAM5yUsKL6Tkj3U8Yfg7aki1Rm-5z-eN3KgIyTjkjaxeFl6GlVZIdAU="
    },
    {
        "id": 2,
        "name": "Second Account",
        "api_id": 32056594,
        "api_hash": "04ef0f504c97a006d0cafe0f45d345fc",
        "phone": "+916355570663",
        "session": "1BVtsOIwBuzirqArO5vBy70DEEnenKzALvheZ9vqQwkwjW-4lndYHX7L_iCuTrpr7u0lqoWBXbBr4_XDMAsalrydcW0LM1TU21gWzJgRwgkARO__DAlcHIys5JQ5hSyrVQqq8eIY8zPJyFI7k0KMZV3yJo121bFpzgnORMj-YNK7l00g96ih9z-G4PbZpvGgObrtZMGxeu8rQ64kXALuHj4S5e924zV3u9MdtxX2QEQ27D6504oWjnjIVcB1bScNDK5ezHbBttJ9VWP6gERigXILpeBTnPuDYS_c8UCwhOAZFeeSCLYrAFtDOI8Dqrceo-u-NXsgu_76UdJUZ6weJlTKjIUCBA7w="
    },
    {
        "id": 3,
        "name": "Third Account",
        "api_id": 33272640,
        "api_hash": "bb1df63726fabb470b0e3f7262511a9b",
        "phone": "+916306499318",
        "session": "1BVtsOJcBu17g7yxmN3Pgny33Jwdc1dLAoQOeU_lziXEU6jBGIwlSwVph6_lPmOXPTi-9K3qA6HaSiIeiekW0zQ37zUPAGl9hI1yTTZ0mnyv0npZTaygrOunNtBZ7XgXFunqVbJfbepABApnJMdSg4J7loF33A9ZPQMbCohaBjC30ewWHDd01mA7SpdhD69Jcir3NP8mDMU89TJ_MaOQ2rTWnX7b9d5IwSivIa_zMopujOY6bAPUIJAvIi3hkJJY-yHLfEtj97OWq6dh23uZGVSOKBmeiJjJ6bWAYN9kHGs4RDIY3OuA-gjyHsSrWHlyBm6EvffP5uuqfbjHtQiEFOtaCVwWBXg0="
    },
    {
        "id": 4,
        "name": "Fourth Account",
        "api_id": 39538277,
        "api_hash": "17aa161a9eaafef73a0e7e5aa9a665b5",
        "phone": "+919870857249",
        "session": "1BVtsOHABu1fba1ngqBUltmcvczZBg2eq9DAVjWEGh9i2bS_U6JfoF9zifptnjSn8nRSK_RlTST-GTX0gBEm0BTQLWWLf3JqslbDcGlLzsZowZiWaL0zwE5AshqgUNFIxN56FlAQDd0TY29Zzd4LnranOjC7TM0HObLwG7yiMXy4iTRsrYQNHJS1sYw-4yh3_ytc8pMC7pzCu-v8pxDCJZbec2hgwjE82NbN_YSeAORa3PBCPMz_km4a663Ka47j89Qw8IWtbg_vTxsGQnfFPPGdk48v3hwMg-lG6nbFs5a8gStL3LDF346NIOT8h23fTYbM8IzV2qFEKmhsE68FKo5fCtLai-X4="
    },
    {
        "id": 5,
        "name": "Fifth Account",
        "api_id": 34874968,
        "api_hash": "ef6de5c8b022888bcb58b690aab26eea",
        "phone": "+18459083686",
        "session": "1AZWarzQBuwboQHEImyNT4oHajE00iteyOOzwFbjQp7Q1MjrO_eNZQWVZTtazEq4XKA6NqtthiFDBrsbwNAXRK0UnO_6cpUEiFhvjQF4ozme9D33B82nwJyAKs1KpU6ZaABDieJLsvX31_rXgmxGBIyG-XzoikSIjniWNW7Fv_0_Y9SOu0aN9xL_K3C2VDAO-0tXVM_qdwS7irl1VqEsR0SD_Gq7O4C7m1A3YAbHobcnasCKqaA5nnLTp-E1xTEHODJDjRObD8hT0lw_U5SjEVDg5APAn2oWH4GyRqhrS45Fgzr_MBsWBkYGZAMYaqXIxrncrSUPaFlu0eSG4T6scbvo-Ouuucx4="
    }
]

ACCOUNTS_CONFIG = []
for d_acc in DEFAULT_ACCOUNTS:
    aid = d_acc["id"]
    api_id_env = (os.environ.get(f"API_ID_{aid}") or "").strip()
    api_hash_env = (os.environ.get(f"API_HASH_{aid}") or "").strip()
    phone_env = (os.environ.get(f"PHONE_{aid}") or "").strip()
    session_env = (os.environ.get(f"SESSION_{aid}") or os.environ.get(f"SESSION_STRING_{aid}") or "").strip()

    acc_entry = {
        "id": aid,
        "name": (os.environ.get(f"NAME_{aid}") or "").strip() or d_acc["name"],
        "api_id": int(api_id_env) if api_id_env.isdigit() else d_acc["api_id"],
        "api_hash": api_hash_env if api_hash_env else d_acc["api_hash"],
        "phone": phone_env if phone_env else d_acc["phone"],
        "session": session_env if session_env else d_acc["session"]
    }
    ACCOUNTS_CONFIG.append(acc_entry)

ACCOUNTS_BY_ID = {acc["id"]: acc for acc in ACCOUNTS_CONFIG}
FILE = "settings.json"
BACKUP_TAG = "#USERBOT_5_STATE_BACKUP"
START_TIME = time.time()

PIN_REACTION = "🤣"

DEFAULT_NC_TITLES = [
    "🔥 ALPHA ZONE 🔥",
    "⚡ THUNDER REIGN ⚡",
    "👑 APEX EMPIRE 👑",
    "💎 NITRO KINGS 💎",
    "🚀 SUPREME RULE 🚀"
]

DEFAULT_GC_REPLIES = [
    "Hello! Currently away, will reply shortly ⚡",
    "Active in group, message acknowledged 👍",
    "Busy at the moment, checking notifications later 🚀",
    "Auto-reply active. Stay tuned! 💬",
    "Ping received. I will review this soon 🔥"
]

DEFAULT_DM_REPLIES = [
    "Hey! Currently away from DM, will respond soon ⚡",
    "Message received in private chat 👍",
    "Please hold on, reviewing DMs shortly 🚀",
    "Auto-responder active for direct messages 💬",
    "Thanks for reaching out! Will get back to you soon 🔥"
]

GC_REPLIES = list(DEFAULT_GC_REPLIES)
DM_REPLIES = list(DEFAULT_DM_REPLIES)
NC_TITLES = list(DEFAULT_NC_TITLES)
NC_INT, VANISH, MAX_REP, COOLDOWN = 3.0, 1.5, 3, 1.5

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout
)
logging.getLogger("telethon.network.mtprotosender").setLevel(logging.WARNING)
logging.getLogger("telethon.client.telegrambaseclient").setLevel(logging.WARNING)

# --- MULTI-ACCOUNT STATE & TELETHON CLIENT POOL ---
ACCOUNT_STATES = {1: True, 2: True, 3: True, 4: True, 5: True}
CLIENTS = {}
CLIENT_RUN_TASKS = {}
RECONNECT_LOCKS = {}
MY_IDS = {}
USER_INFOS = {}
LAST_HEARTBEAT = {}
STOP_EVENT = None
RENDER_SERVER = None
MAIN_LOOP = None
SAVE_LOCK = None

# --- STRICTLY PER-ACCOUNT ISOLATED STATE ---
ACC_DATA = {}


def get_acc_data(acc_id):
    if acc_id not in ACC_DATA:
        ACC_DATA[acc_id] = {
            "REPLY_CHATS": set(),
            "MUTE_CHATS": set(),
            "LOCK_CHATS": set(),
            "UNMUTE_EXEMPTS": set(),      # Exceptional unmute for DMs/Users/GCs
            "GC_UNMUTE_EXEMPTS": set(),   # Exceptional unmute specifically for GC/Channels
            "DEL_NAME_CHATS": set(),
            "PIN_CHATS": set(),
            "PIN_EXEMPTS": set(),
            "PIN_DEL_CHATS": set(),
            "PIN_ALL": False,
            "PIN_DEL_ALL": False,
            "MUTE_ALL": False,            # Global DM-only mute
            "MUTE_GC_ALL": False,         # Global GC & Channel-only mute
            "T_REPLY": {},
            "T_CUSTOM": {},
            "T_MUTE": {},
            "T_LOCK": {},
            "T_NC_R": {},
            "T_NC_M": {},
            "T_NC_L": {},
            "T_DELNAME": {},
            "GC_LOCK": {},
            "REACT_TARGETS": {},
            "REACT_ALL": "",
            "REACT_ALL_CHATS": {},
            "CUSTOM_CMDS": {},
            "NC_ACTIVE": {}
        }
    return ACC_DATA[acc_id]


for _i in range(1, 6):
    get_acc_data(_i)

# --- BOUNDED RUNTIME CACHES (512MB RAM SAFE) ---
PIN_PROCESSED = set()
PIN_NOTIF_REACTED = set()
PIN_NOTIF_DELETED = set()
RECENT_DELETED = set()
CACHE, LAST_REP, NC_TASKS, NC_SETUP, SPAM_TASKS = {}, {}, {}, {}, {}
GC_INDEX, DM_INDEX = {}, {}
USER_CACHE = {}
ENTITY_CACHE = {}


def clean_session_str(raw):
    if not raw or not isinstance(raw, str):
        return ""
    return raw.strip(" \n\r\t\u3164\u200b\ufeff")


def id_variants(x):
    """Returns all possible integer forms of a peer/chat ID (raw, negative, -100 prefixed) so exemptions never miss."""
    if x is None:
        return set()
    try:
        val = int(x)
    except Exception:
        return {x}
    s = str(abs(val))
    variants = {val, abs(val), -abs(val)}
    if s.startswith("100") and len(s) > 10:
        raw = int(s[3:])
        variants.update({raw, -raw})
    else:
        variants.add(int(f"-100{s}"))
    return variants


def is_in_id_set(target_id, id_set):
    if target_id is None or not id_set:
        return False
    return bool(id_variants(target_id) & id_set)


def add_to_id_set(target_id, id_set):
    if target_id is not None:
        id_set.add(int(target_id))


def remove_from_id_set(target_id, id_set):
    if target_id is not None:
        for v in id_variants(target_id):
            id_set.discard(v)


def is_target_user(acc_id, cid, uid):
    if not uid:
        return False
    st = get_acc_data(acc_id)
    for d in (st["T_DELNAME"], st["T_NC_L"], st["T_NC_M"], st["T_NC_R"], st["T_LOCK"], st["T_MUTE"], st["T_REPLY"]):
        if cid in d and uid in d[cid]:
            return True
    if cid in st["T_CUSTOM"] and uid in st["T_CUSTOM"][cid]:
        return True
    return False


# =====================================================================
# REMOTE CHAT & USER RESOLVERS (CONTROL ANY CHAT FROM ANY CHAT)
# =====================================================================
def _extract_peer_token(tok):
    tok = tok.strip(",; ")
    if "t.me/" in tok:
        part = tok.split("t.me/", 1)[1].strip("/").split("/")[0]
        if part and not part.startswith("+"):
            return f"@{part}"
    return tok


async def resolve_remote_chat(client, e, arg=""):
    arg = (arg or "").strip()
    if not arg:
        return e.chat_id, ""
    tokens = arg.split()
    last_tok = _extract_peer_token(tokens[-1])
    if last_tok.startswith("@") or re.match(r"^-?\d{5,}$", last_tok):
        try:
            ent = await client.get_entity(int(last_tok) if last_tok.lstrip("-").isdigit() else last_tok)
            cid = utils.get_peer_id(ent)
            rem = " ".join(tokens[:-1]).strip()
            return cid, rem
        except Exception:
            if last_tok.lstrip("-").isdigit():
                return int(last_tok), " ".join(tokens[:-1]).strip()
    return e.chat_id, arg


# =====================================================================
# ACTIVE TELEGRAM RPC HEARTBEAT & RENDER HEALTH SERVER
# =====================================================================
async def verify_all_sockets(force_catchup=False):
    for aid in (1, 2, 3, 4, 5):
        if not ACCOUNT_STATES.get(aid, False):
            continue

        lock = RECONNECT_LOCKS.setdefault(aid, asyncio.Lock())
        if lock.locked():
            continue

        cl = CLIENTS.get(aid)
        if not cl or not cl.is_connected():
            await start_account(aid, force_fresh=True)
            continue

        try:
            await asyncio.wait_for(cl(functions.updates.GetStateRequest()), timeout=10.0)
            LAST_HEARTBEAT[aid] = time.time()
            if force_catchup:
                await asyncio.wait_for(cl.catch_up(), timeout=10.0)
        except Exception as exc:
            err_txt = str(exc) or type(exc).__name__
            logging.warning(f"🚨 Zombie socket on Account {aid} ({err_txt}), rebuilding fresh client...")
            await start_account(aid, force_fresh=True)


async def start_render_health_server():
    port_env = (os.environ.get("PORT") or "").strip()
    port = int(port_env) if port_env.isdigit() else 10000

    async def handle_http_request(reader, writer):
        try:
            await reader.readline()
            while True:
                header = await reader.readline()
                if not header or header == b"\r\n":
                    break

            if MAIN_LOOP and MAIN_LOOP.is_running():
                asyncio.create_task(verify_all_sockets(force_catchup=True))

            active_accs = [aid for aid, is_on in ACCOUNT_STATES.items() if is_on]
            conn_accs = [aid for aid, cl in CLIENTS.items() if cl and cl.is_connected()]
            body_dict = {
                "status": "healthy",
                "service": "Telethon 5-Account Unified Userbot",
                "active_accounts": active_accs,
                "connected_clients": conn_accs,
                "timestamp": int(time.time()),
                "render_port": port
            }
            body = json.dumps(body_dict, indent=2).encode("utf-8")
            response = (
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: application/json; charset=utf-8\r\n"
                b"Content-Length: " + str(len(body)).encode("ascii") + b"\r\n"
                b"Connection: close\r\n\r\n" + body
            )
            writer.write(response)
            await writer.drain()
        except Exception:
            pass
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass

    try:
        server = await asyncio.start_server(handle_http_request, "0.0.0.0", port, reuse_address=True)
        logging.info(f"🌐 [Render Health Server] Listening on 0.0.0.0:{port}")
        return server
    except Exception as exc:
        logging.warning(f"⚠️ [Render Health Server] Port {port} warning: {exc}")
        return None


# =====================================================================
# CONFIG PERSISTENCE (settings.json + PRIMARY SAVED MESSAGES BACKUP)
# =====================================================================
def _build_state_dict():
    per_acc = {}
    for aid in (1, 2, 3, 4, 5):
        st = get_acc_data(aid)
        per_acc[str(aid)] = {
            "r": list(st["REPLY_CHATS"]),
            "m": list(st["MUTE_CHATS"]),
            "l": list(st["LOCK_CHATS"]),
            "u": list(st["UNMUTE_EXEMPTS"]),
            "gu": list(st["GC_UNMUTE_EXEMPTS"]),
            "all_dm": st["MUTE_ALL"],
            "all_gc": st["MUTE_GC_ALL"],
            "del_name_chats": list(st["DEL_NAME_CHATS"]),
            "pin": list(st["PIN_CHATS"]),
            "pin_all": st["PIN_ALL"],
            "pin_del": list(st["PIN_DEL_CHATS"]),
            "pin_del_all": st["PIN_DEL_ALL"],
            "pin_exempt": list(st["PIN_EXEMPTS"]),
            "tr": {str(k): list(v) for k, v in st["T_REPLY"].items()},
            "tc": {str(k): {str(uk): uv for uk, uv in v.items()} for k, v in st["T_CUSTOM"].items()},
            "tm": {str(k): list(v) for k, v in st["T_MUTE"].items()},
            "tl": {str(k): list(v) for k, v in st["T_LOCK"].items()},
            "ncr": {str(k): list(v) for k, v in st["T_NC_R"].items()},
            "ncm": {str(k): list(v) for k, v in st["T_NC_M"].items()},
            "ncl": {str(k): list(v) for k, v in st["T_NC_L"].items()},
            "tdel": {str(k): list(v) for k, v in st["T_DELNAME"].items()},
            "gc_lock": {str(k): v for k, v in st["GC_LOCK"].items()},
            "react_targets": st["REACT_TARGETS"],
            "react_all": st["REACT_ALL"],
            "react_all_chats": st["REACT_ALL_CHATS"],
            "custom_cmds": st["CUSTOM_CMDS"],
            "nc_active": st["NC_ACTIVE"]
        }

    return {
        "accounts": {str(k): bool(v) for k, v in ACCOUNT_STATES.items()},
        "sessions": {str(acc["id"]): clean_session_str(acc["session"]) for acc in ACCOUNTS_CONFIG if len(clean_session_str(acc["session"])) > 50},
        "pin_reaction": PIN_REACTION,
        "gc_replies": GC_REPLIES,
        "dm_replies": DM_REPLIES,
        "nc_titles": NC_TITLES,
        "per_acc": per_acc
    }


def _apply_state_dict(d):
    global GC_REPLIES, DM_REPLIES, NC_TITLES, PIN_REACTION
    saved_accounts = d.get("accounts", {})
    for acc in ACCOUNTS_CONFIG:
        aid = acc["id"]
        if str(aid) in saved_accounts:
            ACCOUNT_STATES[aid] = bool(saved_accounts[str(aid)])
        elif aid in saved_accounts:
            ACCOUNT_STATES[aid] = bool(saved_accounts[aid])

    saved_sessions = d.get("sessions", {})
    for k, v in saved_sessions.items():
        if k.isdigit() and int(k) in ACCOUNTS_BY_ID and len(clean_session_str(v)) > 50:
            ACCOUNTS_BY_ID[int(k)]["session"] = clean_session_str(v)

    PIN_REACTION = str(d.get("pin_reaction", "🤣"))
    saved_gc = d.get("gc_replies", [])
    saved_dm = d.get("dm_replies", [])
    saved_nc = d.get("nc_titles", [])
    if isinstance(saved_gc, list) and len(saved_gc) >= 5:
        GC_REPLIES[:] = saved_gc[:5]
    if isinstance(saved_dm, list) and len(saved_dm) >= 5:
        DM_REPLIES[:] = saved_dm[:5]
    if isinstance(saved_nc, list) and len(saved_nc) >= 2:
        NC_TITLES[:] = saved_nc[:10]

    per_acc = d.get("per_acc", {})
    if per_acc:
        for k_aid, ad in per_acc.items():
            if not k_aid.isdigit():
                continue
            st = get_acc_data(int(k_aid))
            st["REPLY_CHATS"].clear(); st["REPLY_CHATS"].update(ad.get("r", []))
            st["MUTE_CHATS"].clear(); st["MUTE_CHATS"].update(ad.get("m", []))
            st["LOCK_CHATS"].clear(); st["LOCK_CHATS"].update(ad.get("l", []))
            st["UNMUTE_EXEMPTS"].clear(); st["UNMUTE_EXEMPTS"].update(ad.get("u", []))
            st["GC_UNMUTE_EXEMPTS"].clear(); st["GC_UNMUTE_EXEMPTS"].update(ad.get("gu", []))
            st["DEL_NAME_CHATS"].clear(); st["DEL_NAME_CHATS"].update(ad.get("del_name_chats", []))
            st["MUTE_ALL"] = bool(ad.get("all_dm", False))
            st["MUTE_GC_ALL"] = bool(ad.get("all_gc", False))
            st["PIN_CHATS"].clear(); st["PIN_CHATS"].update(ad.get("pin", []))
            st["PIN_ALL"] = bool(ad.get("pin_all", False))
            st["PIN_DEL_CHATS"].clear(); st["PIN_DEL_CHATS"].update(ad.get("pin_del", []))
            st["PIN_DEL_ALL"] = bool(ad.get("pin_del_all", False))
            st["PIN_EXEMPTS"].clear(); st["PIN_EXEMPTS"].update(ad.get("pin_exempt", []))
            for k, v in ad.get("tr", {}).items(): st["T_REPLY"][int(k)] = set(v)
            for k, v in ad.get("tc", {}).items(): st["T_CUSTOM"][int(k)] = {int(uk): uv for uk, uv in v.items()}
            for k, v in ad.get("tm", {}).items(): st["T_MUTE"][int(k)] = set(v)
            for k, v in ad.get("tl", {}).items(): st["T_LOCK"][int(k)] = set(v)
            for k, v in ad.get("ncr", {}).items(): st["T_NC_R"][int(k)] = set(v)
            for k, v in ad.get("ncm", {}).items(): st["T_NC_M"][int(k)] = set(v)
            for k, v in ad.get("ncl", {}).items(): st["T_NC_L"][int(k)] = set(v)
            for k, v in ad.get("tdel", {}).items(): st["T_DELNAME"][int(k)] = set(v)
            for k, v in ad.get("gc_lock", {}).items(): st["GC_LOCK"][int(k)] = v
            st["REACT_TARGETS"] = ad.get("react_targets", {})
            st["REACT_ALL"] = ad.get("react_all", "")
            st["REACT_ALL_CHATS"] = ad.get("react_all_chats", {})
            st["CUSTOM_CMDS"] = ad.get("custom_cmds", {})
            st["NC_ACTIVE"] = ad.get("nc_active", {})


async def sync_backup_to_tg():
    global SAVE_LOCK
    primary = CLIENTS.get(1)
    if not primary or not primary.is_connected():
        return
    if SAVE_LOCK is None:
        SAVE_LOCK = asyncio.Lock()

    async with SAVE_LOCK:
        try:
            d = _build_state_dict()
            compact = json.dumps(d, separators=(",", ":"), ensure_ascii=False)
            payload = f"{BACKUP_TAG}\n```json\n{compact}\n```"
            if len(payload) > 4050:
                for aid in (1, 2, 3, 4, 5):
                    st = get_acc_data(aid)
                    if len(st["UNMUTE_EXEMPTS"]) > 30:
                        st["UNMUTE_EXEMPTS"] = set(list(st["UNMUTE_EXEMPTS"])[-30:])
                    if len(st["GC_UNMUTE_EXEMPTS"]) > 30:
                        st["GC_UNMUTE_EXEMPTS"] = set(list(st["GC_UNMUTE_EXEMPTS"])[-30:])
                d = _build_state_dict()
                compact = json.dumps(d, separators=(",", ":"), ensure_ascii=False)
                payload = f"{BACKUP_TAG}\n```json\n{compact}\n```"

            async for msg in primary.iter_messages("me", search=BACKUP_TAG, limit=1):
                if msg.text != payload:
                    await msg.edit(payload)
                return
            sent = await primary.send_message("me", payload)
            try:
                await sent.pin(notify=False)
            except Exception:
                pass
        except Exception as exc:
            logging.debug(f"Telegram backup sync warning: {exc}")


async def load_backup_from_tg():
    primary = CLIENTS.get(1)
    if not primary or not primary.is_connected():
        return
    try:
        async for msg in primary.iter_messages("me", search=BACKUP_TAG, limit=1):
            if msg.text and "```json\n" in msg.text:
                raw = msg.text.split("```json\n", 1)[1].split("\n```", 1)[0]
                loaded = json.loads(raw)
                _apply_state_dict(loaded)
                save_cfg(sync_tg=False)
                logging.info("✅ Restored settings & sessions from Primary Saved Messages!")
                return
    except Exception as exc:
        logging.debug(f"Telegram backup load warning: {exc}")


def save_cfg(sync_tg=True):
    try:
        d = _build_state_dict()
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2, ensure_ascii=False)
        if sync_tg and MAIN_LOOP and MAIN_LOOP.is_running():
            asyncio.create_task(sync_backup_to_tg())
    except Exception as exc:
        logging.error(f"Error saving config: {exc}")


def load_cfg():
    if not os.path.exists(FILE):
        return
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        _apply_state_dict(d)
    except Exception as exc:
        logging.error(f"Error loading config: {exc}")


# =====================================================================
# FAST ASYNC HELPERS
# =====================================================================
async def _delayed_delete(msg, delay):
    try:
        await asyncio.sleep(delay)
        await msg.delete()
    except Exception:
        pass


async def fb(e, txt, d=VANISH):
    try:
        target = await e.edit(txt, parse_mode="md")
        if d:
            asyncio.create_task(_delayed_delete(target or e, d))
    except Exception:
        try:
            target = await e.edit(txt, parse_mode=None)
            if d:
                asyncio.create_task(_delayed_delete(target or e, d))
        except Exception:
            pass


class TargetUser:
    def __init__(self, uid, first_name=None, username=None):
        self.id = uid
        self.first_name = first_name or f"User_{uid}"
        self.username = username
        self.title = None


async def get_targets(client, e, arg=""):
    targets = []
    if e.is_reply:
        try:
            r = await e.get_reply_message()
            if r and r.sender_id:
                s = getattr(r, '_sender', None) or getattr(r, 'sender', None)
                if not s:
                    try:
                        s = await r.get_sender()
                    except Exception:
                        s = None
                targets.append(s if s else TargetUser(r.sender_id))
        except Exception:
            pass

    tokens = [_extract_peer_token(p) for p in (arg or "").split() if _extract_peer_token(p)]
    for tok in tokens:
        clean_tok = tok.lstrip("-@")
        if clean_tok.isdigit():
            uid = int(tok.lstrip("@"))
            try:
                ent = await client.get_entity(uid)
                if ent and ent not in targets:
                    targets.append(ent)
            except Exception:
                targets.append(TargetUser(uid))
        else:
            try:
                ent = await client.get_entity(tok)
                if ent and ent not in targets:
                    targets.append(ent)
            except Exception:
                pass
    return targets


def uname(u):
    if not u:
        return "@User"
    if getattr(u, "username", None):
        return f"@{u.username}"
    uid = getattr(u, "id", None)
    raw_name = (getattr(u, "first_name", "") or getattr(u, "title", "") or f"User_{uid or ''}").strip()
    clean_name = re.sub(r"[\[\]\(\)*_`]", "", raw_name).strip() or f"User_{uid}"
    if uid:
        return f"[{clean_name}](tg://user?ID={uid})"
    return f"@{clean_name}"


async def get_mention(e):
    sid = e.sender_id
    if not sid:
        return "@there"
    if sid in USER_CACHE:
        return USER_CACHE[sid]
    s = getattr(e, '_sender', None) or getattr(e, 'sender', None)
    if not s:
        try:
            s = await e.get_sender()
        except Exception:
            s = None
    mention = uname(s) if s else f"[User](tg://user?ID={sid})"
    if len(USER_CACHE) > 400:
        USER_CACHE.clear()
    USER_CACHE[sid] = mention
    return mention


def is_media(m):
    return m and not isinstance(m, (MessageMediaWebPage, MessageMediaEmpty, MessageMediaUnsupported))


def cache(m):
    if not m or not getattr(m, "chat_id", None) or not getattr(m, "id", None):
        return
    if len(CACHE) > 400:
        CACHE.clear()
    CACHE[(m.chat_id, m.id)] = {
        "cid": m.chat_id,
        "sid": getattr(m, "sender_id", None),
        "text": m.text or m.raw_text or "",
        "media": m.media if is_media(m.media) else None
    }


async def toggle_target(client, acc_id, e, arg, dic, label, is_stop=False):
    st = get_acc_data(acc_id)
    cid, rem_arg = await resolve_remote_chat(client, e, arg)
    t = await get_targets(client, e, rem_arg)

    if is_stop:
        if t and cid in dic:
            for x in t:
                dic[cid].discard(x.id)
            msg = f"🛑 {label} OFF [Acc {acc_id}]: " + ", ".join(uname(x) for x in t)
        elif cid in dic:
            dic[cid].clear()
            msg = f"🛑 All {label} cleared for `{cid}` [Acc {acc_id}]."
        else:
            msg = f"ℹ️ No active {label} in `{cid}` [Acc {acc_id}]."
    else:
        if not t:
            return await fb(e, "⚠️ **Specify @username, ID, or reply to a message.**")
        dic.setdefault(cid, set()).update(x.id for x in t)
        if dic in (st["T_MUTE"], st["T_LOCK"], st["T_NC_M"], st["T_NC_L"]):
            for x in t:
                remove_from_id_set(x.id, st["UNMUTE_EXEMPTS"])
                remove_from_id_set(x.id, st["GC_UNMUTE_EXEMPTS"])
        msg = f"🎯 **{label} ON [Acc {acc_id}]** ({len(t)}): " + ", ".join(uname(x) for x in t)

    save_cfg()
    return await fb(e, msg)


# =====================================================================
# MESSAGE PINNING ENGINE (PER-ACCOUNT ISOLATED)
# =====================================================================
def should_auto_pin(acc_id, cid):
    if not cid:
        return False
    st = get_acc_data(acc_id)
    if cid in st["PIN_EXEMPTS"]:
        return False
    if st["PIN_ALL"]:
        return True
    return cid in st["PIN_CHATS"]


def should_delete_pin_notification(acc_id, cid):
    if not cid:
        return False
    st = get_acc_data(acc_id)
    if st["PIN_DEL_ALL"]:
        return True
    return cid in st["PIN_DEL_CHATS"]


def is_pin_action(m):
    if not m:
        return False
    act = getattr(m, "action", None)
    if act is not None:
        if isinstance(act, MessageActionPinMessage) or type(act).__name__ == "MessageActionPinMessage":
            return True
    if getattr(m, "new_pin", False):
        return True
    return False


async def pin_own_message(client, acc_id, msg):
    if not msg or not getattr(msg, "id", None) or not getattr(msg, "chat_id", None):
        return
    cid = msg.chat_id
    mid = msg.id
    key = (acc_id, cid, mid)
    if key in PIN_PROCESSED:
        return
    PIN_PROCESSED.add(key)
    if len(PIN_PROCESSED) > 1500:
        PIN_PROCESSED.clear()

    try:
        if hasattr(msg, "pin"):
            try:
                await msg.pin(notify=False)
                return
            except Exception:
                pass
        await client.pin_message(cid, mid, notify=False)
    except Exception:
        pass


async def toggle_pin(client, acc_id, e, arg, is_stop=False):
    st = get_acc_data(acc_id)
    cid = e.chat_id
    tokens = [_extract_peer_token(p) for p in (arg or "").split() if _extract_peer_token(p)]
    clean_tokens = [t for t in tokens if t.lower() not in ("on", "off")]

    if not clean_tokens:
        if is_stop:
            st["PIN_CHATS"].discard(cid)
            save_cfg()
            return await fb(e, f"🛑 **PIN OFF [Acc {acc_id}]**")
        else:
            st["PIN_CHATS"].add(cid)
            st["PIN_EXEMPTS"].discard(cid)
            save_cfg()
            return await fb(e, f"✅ **PIN ON [Acc {acc_id}]**")

    resolved_chats = []
    unresolved_chats = []
    for tok in clean_tokens:
        clean_tok = tok.lstrip("-")
        try:
            if clean_tok.isdigit():
                target_id = int(tok)
                ent = await client.get_entity(target_id)
                chat_id = utils.get_peer_id(ent)
                name = getattr(ent, "title", None) or getattr(ent, "first_name", None) or str(target_id)
                resolved_chats.append((chat_id, name))
            else:
                ent = await client.get_entity(tok)
                chat_id = utils.get_peer_id(ent)
                name = getattr(ent, "title", None) or getattr(ent, "first_name", None) or tok
                resolved_chats.append((chat_id, name))
        except Exception:
            unresolved_chats.append(tok)

    if not resolved_chats:
        return await fb(e, f"⚠️ Could not resolve specified chat(s): {', '.join(unresolved_chats)}")

    if is_stop:
        for ch_id, _ in resolved_chats:
            st["PIN_CHATS"].discard(ch_id)
        msg = f"🛑 **PIN OFF [Acc {acc_id}]** ({len(resolved_chats)} chats): " + ", ".join(name for _, name in resolved_chats)
    else:
        for ch_id, _ in resolved_chats:
            st["PIN_CHATS"].add(ch_id)
            st["PIN_EXEMPTS"].discard(ch_id)
        msg = f"✅ **PIN ON [Acc {acc_id}]** ({len(resolved_chats)} chats): " + ", ".join(name for _, name in resolved_chats)

    save_cfg()
    return await fb(e, msg)


# =====================================================================
# PIN NOTIFICATION HANDLER & REACTION
# =====================================================================
async def react_to_pin_notification(client, m):
    try:
        cid = getattr(m, "chat_id", None)
        mid = getattr(m, "id", None)
        if not cid or not mid:
            return
        from telethon.tl.functions.messages import SendReactionRequest
        from telethon.tl.types import ReactionEmoji
        peer = m.input_chat if getattr(m, "input_chat", None) else await client.get_input_entity(cid)
        await client(SendReactionRequest(
            peer=peer,
            msg_id=mid,
            reaction=[ReactionEmoji(emoticon=PIN_REACTION)]
        ))
    except Exception:
        pass


async def handle_pin_notification(client, acc_id, m):
    if not m or not getattr(m, "chat_id", None) or not getattr(m, "id", None):
        return
    cid = m.chat_id
    mid = m.id
    sid = getattr(m, "sender_id", None) or getattr(m, "user_id", None)
    my_id = MY_IDS.get(acc_id)
    is_out = getattr(m, "out", False) or (sid == my_id)

    if is_out:
        if (acc_id, cid, mid) in PIN_NOTIF_REACTED:
            return
        PIN_NOTIF_REACTED.add((acc_id, cid, mid))
        if len(PIN_NOTIF_REACTED) > 1500:
            PIN_NOTIF_REACTED.clear()
        asyncio.create_task(react_to_pin_notification(client, m))
        return

    if should_delete_pin_notification(acc_id, cid):
        if (acc_id, cid, mid) in PIN_NOTIF_DELETED:
            return
        PIN_NOTIF_DELETED.add((acc_id, cid, mid))
        if len(PIN_NOTIF_DELETED) > 1500:
            PIN_NOTIF_DELETED.clear()
        try:
            await m.delete()
        except Exception:
            pass


# =====================================================================
# CONTINUOUS NAME CHANGER (NC) ENGINE (PER-ACCOUNT ISOLATED)
# =====================================================================
async def execute_title_change(client, acc_id, cid, title):
    try:
        cache_key = (acc_id, cid)
        cached_info = ENTITY_CACHE.get(cache_key)
        if not cached_info:
            entity = await client.get_entity(cid)
            is_channel = getattr(entity, "megagroup", False) or getattr(entity, "broadcast", False) or isinstance(entity, Channel)
            input_entity = await client.get_input_entity(cid)
            cached_info = {"input": input_entity, "is_channel": is_channel, "raw_id": getattr(entity, "id", abs(cid))}
            ENTITY_CACHE[cache_key] = cached_info

        if cached_info["is_channel"]:
            await client(EditTitleRequest(channel=cached_info["input"], title=title))
        else:
            await client(EditChatTitleRequest(chat_id=cached_info["raw_id"], title=title))
        return True, "Success"
    except errors.FloodWaitError as err:
        return False, f"FloodWait: {err.seconds}s"
    except errors.ChatAdminRequiredError:
        return False, "ChatAdminRequired"
    except errors.ChatNotModifiedError:
        return True, "Title already set"
    except Exception as exc:
        ENTITY_CACHE.pop((acc_id, cid), None)
        return False, str(exc)


async def nc_worker(client, acc_id, cid, names):
    i = 0
    task_key = (acc_id, cid)
    try:
        while task_key in NC_TASKS:
            title = names[i % len(names)]
            I += 1
            ok, reason = await execute_title_change(client, acc_id, cid, title)
            if not ok:
                if reason == "ChatAdminRequired":
                    try:
                        await client.send_message(cid, f"⚠️ **[Acc {acc_id}] Auto-NC Stopped:** 'Change Group Info' admin rights required.")
                    except Exception:
                        pass
                    break
                elif "FloodWait" in reason:
                    try:
                        wait_sec = int(reason.split(":")[1].replace("s", "").strip())
                        await asyncio.sleep(wait_sec + 1)
                    except Exception:
                        await asyncio.sleep(10)
            await asyncio.sleep(NC_INT)
    except asyncio.CancelledError:
        pass
    finally:
        NC_TASKS.pop(task_key, None)


def start_nc(client, acc_id, cid, names):
    stop_nc_task(acc_id, cid)
    clean_names = [n.strip() for n in names if n.strip()]
    if not clean_names:
        clean_names = list(DEFAULT_NC_TITLES)
    get_acc_data(acc_id)["NC_ACTIVE"][str(cid)] = clean_names
    NC_TASKS[(acc_id, cid)] = asyncio.create_task(nc_worker(client, acc_id, cid, clean_names))


def stop_nc_task(acc_id, cid):
    task_key = (acc_id, cid)
    if task_key in NC_TASKS:
        try:
            NC_TASKS[task_key].cancel()
            del NC_TASKS[task_key]
        except Exception:
            pass
    get_acc_data(acc_id)["NC_ACTIVE"].pop(str(cid), None)
    NC_SETUP.pop(task_key, None)


# =====================================================================
# 5-ACCOUNT ON/OFF MANAGEMENT ENGINE (FRESH CLIENT REBUILD ON DROP)
# =====================================================================
def keep_client_alive(acc_id, cl):
    old_t = CLIENT_RUN_TASKS.get(acc_id)
    if old_t and not old_t.done():
        old_t.cancel()

    async def _runner():
        try:
            await cl.catch_up()
            await cl.run_until_disconnected()
        except asyncio.CancelledError:
            return
        except Exception:
            pass

        if ACCOUNT_STATES.get(acc_id, False) and CLIENTS.get(acc_id) is cl:
            await asyncio.sleep(3)
            await start_account(acc_id, force_fresh=True)

    CLIENT_RUN_TASKS[acc_id] = asyncio.create_task(_runner())


async def start_account(acc_id, force_fresh=False):
    conf = ACCOUNTS_BY_ID.get(acc_id)
    if not conf:
        return False, f"Account {acc_id} does not exist"

    lock = RECONNECT_LOCKS.setdefault(acc_id, asyncio.Lock())
    async with lock:
        old_cl = CLIENTS.get(acc_id)
        if old_cl and old_cl.is_connected() and not force_fresh:
            return True, "Already connected"

        if old_cl is not None:
            old_t = CLIENT_RUN_TASKS.pop(acc_id, None)
            if old_t and not old_t.done():
                old_t.cancel()
            CLIENTS.pop(acc_id, None)
            ENTITY_CACHE.clear()
            try:
                if old_cl.is_connected():
                    await asyncio.wait_for(old_cl.disconnect(), timeout=3.0)
            except Exception:
                pass
            del old_cl
            gc.collect()

        raw_session = clean_session_str(conf["session"])
        api_id = conf["api_id"]
        api_hash = conf["api_hash"]
        phone = conf["phone"]

        is_string_session = isinstance(raw_session, str) and len(raw_session) > 50 and not raw_session.endswith(".session")
        session_instance = StringSession(raw_session) if is_string_session else raw_session

        cl = TelegramClient(
            session_instance,
            api_id,
            api_hash,
            entity_cache_limit=45,
            flood_sleep_threshold=30,
            connection_retries=5,
            retry_delay=2,
            auto_reconnect=False
        )
        register_handlers(cl, acc_id)

        try:
            await asyncio.wait_for(cl.connect(), timeout=15.0)
        except Exception as exc:
            err_msg = str(exc) or type(exc).__name__
            return False, f"Connection failed: {err_msg}"

        if not await cl.is_user_authorized():
            try:
                await cl.disconnect()
            except Exception:
                pass
            if not sys.stdin.isatty():
                err_msg = f"Account {acc_id} ({phone}) is not authorized in headless Render. Use *set_session {acc_id} <string>."
                logging.warning(f"⚠️ {err_msg}")
                return False, err_msg
            else:
                try:
                    await cl.start(phone=phone)
                except (EOFError, KeyboardInterrupt):
                    return False, "Interactive login cancelled/EOF"
                except Exception as exc:
                    return False, f"Auth error: {exc}"

        me = await cl.get_me()
        CLIENTS[acc_id] = cl
        MY_IDS[acc_id] = me.id
        LAST_HEARTBEAT[acc_id] = time.time()
        USER_INFOS[acc_id] = {
            "id": me.id,
            "name": me.first_name,
            "username": me.username or "No Username",
            "phone": phone
        }

        keep_client_alive(acc_id, cl)

        for cid_str, titles in list(get_acc_data(acc_id)["NC_ACTIVE"].items()):
            if titles:
                try:
                    start_nc(cl, acc_id, int(cid_str), titles)
                except Exception:
                    pass

        logging.info(f"✅ Account {acc_id} Connected: {me.first_name} (@{me.username or 'None'}) [ID: {me.id}]")
        return True, f"Connected as {me.first_name}"


async def stop_account(acc_id):
    lock = RECONNECT_LOCKS.setdefault(acc_id, asyncio.Lock())
    async with lock:
        old_t = CLIENT_RUN_TASKS.pop(acc_id, None)
        if old_t and not old_t.done():
            old_t.cancel()
        for k in list(NC_TASKS.keys()):
            if k[0] == acc_id:
                NC_TASKS[k].cancel()
                NC_TASKS.pop(k, None)
        cl = CLIENTS.pop(acc_id, None)
        if cl:
            try:
                if cl.is_connected():
                    await asyncio.wait_for(cl.disconnect(), timeout=3.0)
            except Exception:
                pass
            del cl
        MY_IDS.pop(acc_id, None)
        USER_INFOS.pop(acc_id, None)
        gc.collect()


async def toggle_account_cmd(e, acc_num, turn_on):
    if acc_num not in (1, 2, 3, 4, 5):
        return await fb(e, "⚠️ **Invalid account number! Use `*acc <1-5> on` or `*acc <1-5> off`**")

    conf = ACCOUNTS_BY_ID[acc_num]
    phone = conf["phone"]

    if turn_on:
        ACCOUNT_STATES[acc_num] = True
        save_cfg()
        await fb(e, f"⏳ **Starting Account {acc_num}** (`{phone}`)...")
        try:
            ok, res = await start_account(acc_num, force_fresh=True)
            if ok:
                uinfo = USER_INFOS.get(acc_num, {})
                name = uinfo.get("name", f"Acc {acc_num}")
                uid = uinfo.get("id", "Unknown")
                return await fb(e, f"✅ **Account {acc_num} ON**\n👤 {name} (`{phone}`) | ID: `{uid}`")
            else:
                return await fb(e, f"⚠️ **Could not connect Account {acc_num}:** {res}")
        except Exception as exc:
            return await fb(e, f"❌ **Error starting Account {acc_num}:** {exc}")
    else:
        ACCOUNT_STATES[acc_num] = False
        save_cfg()
        await stop_account(acc_num)
        return await fb(e, f"🛑 **Account {acc_num} OFF** (`{phone}`)\n💾 Saved & phone memory freed.")


async def toggle_all_accounts_cmd(e, turn_on):
    if turn_on:
        await fb(e, "⏳ **Enabling All 5 Accounts...**\n_Staggering connections to prevent CPU freeze._")
        results = []
        for aid in (1, 2, 3, 4, 5):
            ACCOUNT_STATES[aid] = True
            try:
                ok, _ = await start_account(aid, force_fresh=True)
                results.append(f"Acc {aid}: {'🟢' if ok else '⚠️'}")
                await asyncio.sleep(1.2)
            except Exception:
                results.append(f"Acc {aid}: ❌")
        save_cfg()
        return await fb(e, f"✅ **All Accounts Enabled:** " + " | ".join(results))
    else:
        caller_acc = 1
        for aid, cl in CLIENTS.items():
            if cl is e.client:
                caller_acc = aid
                break
        for aid in (1, 2, 3, 4, 5):
            if aid != caller_acc:
                ACCOUNT_STATES[aid] = False
                await stop_account(aid)
        save_cfg()
        return await fb(e, f"🛑 **Secondary Accounts Turned OFF**\nAccount {caller_acc} remains active.\n💾 Settings saved.")


async def show_accounts_status(e):
    lines = ["📱 **ACCOUNTS DASHBOARD (5 ACCOUNTS)**"]
    for acc in ACCOUNTS_CONFIG:
        aid = acc["id"]
        phone = acc["phone"]
        is_enabled = ACCOUNT_STATES.get(aid, False)
        cl = CLIENTS.get(aid)
        is_conn = cl is not None and cl.is_connected()
        uinfo = USER_INFOS.get(aid)

        if is_enabled and is_conn and uinfo:
            hb_age = int(time.time() - LAST_HEARTBEAT.get(aid, START_TIME))
            status_badge = f"🟢 **ACTIVE** ({uinfo['name']} | ping {hb_age}s ago)"
        elif is_enabled:
            status_badge = "🟡 **ENABLED** (Reconnecting)"
        else:
            status_badge = "🔴 **OFF** (Sleeping)"

        lines.append(f"• **Account {aid}** (`{phone}`): {status_badge}")

    lines.append("\n💡 **Commands:** `*acc <1-5> on/off` | `*acc all on/off` | `*set_session <1-5> <string>`")
    return await fb(e, "\n".join(lines), d=None)


# =====================================================================
# ㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤᴇ Π ᴇ π ᴢ 0 Πㅤ♚
# =====================================================================
"""📋 **ㅤㅤᴇ Π ᴇ π ᴢ 0 Πㅤ♚ USERBOT ALL COMMANDS & CONTROLS **

📱 **5-ACCOUNT MANAGEMENT & LIVE SESSION REPLACEMENT **
- `*acc <1-5> on` / `*acc <1-5> off` ➔ Turn ON/OFF specific account
- `*acc status` / `*accs` ➔ View status of all 5 accounts
- `*acc all on` / `*acc all off` ➔ Staggered ON / Sleep unused accounts
- `*set_session <1-5> <string>` ➔ Replace & save session string live from Account 1

⚡ **CUSTOM COMMANDS (ADD LIVE FROM ANY CHAT):**
- `*addcmd *trigger | reply text` ➔ Add a new custom command
- `*delcmd *trigger` ➔ Remove a custom command
- `*cmds` ➔ View your added custom commands

📌 **MESSAGE PINNING:**
- `*pin` / `*pin on` / `*stop pin` / `*unpin` / `*pin off` ➔ Auto-pin own messages
- `*pin <IDs/@usernames>` / `*stop pin <IDs/@usernames>` ➔ Multi-chat auto-pin
- `*pinall` / `*stop pinall` / `*unpinall` ➔ Global auto-pinning
- `*pin except` / `*stop pin except` ➔ Exempt chat from global auto-pinning
- `*pindel` / `*stop pindel` / `*pindelall` / `*stop pindelall` ➔ Auto-delete pin notifications

🔄 **CONTINUOUS TITLE CHANGER (NC) & GC LOCK:**
- `*nc` / `*nc n1 | n2 | n3 | n4 | n5` / `*nc setup` / `*stopnc` ➔ Title loop
- `*gc <name>` / `*stop gc` ➔ Lock group name
- `*delname` / `*stop delname` ➔ Auto-delete group name change service messages

🎯 **TARGET NC & TARGET MESSAGES (ISOLATED PER ACCOUNT):**
- `*target nc reply/mute/lock <@user/ID>` & `*stop target nc ...`
- `*target delname <@user/ID>` & `*stop target delname`
- `*target reply <@user/ID>` & `*stop target reply` ➔ 5-slot rotating auto-reply
- `*target <custom_text>` (reply) & `*stop target` ➔ Custom auto-reply to user
- `*target mute <@user/ID>` & `*stop target mute`
- `*target lock <@user/ID>` & `*stop target lock`
- `*target react <emoji>` (reply or `@chat`) & `*stop target react`

👥 **GROUP & CHANNEL COMMANDS (5 Custom Rotating Auto-Replies):**
- `*replyall` / `*stop replyall` (`*unreplyall`)
- `*gcmsgs` / `*setgc <1-5> <msg>`
- `*mutegc` / `*stop mutegc` (`*unmutegc`) ➔ Mute current or target GC/Channel
- `*mutegcall` / `*stop mutegcall` (`*unmutegcall`) ➔ Global mute for ALL Groups & Channels (use `*unmute` to exempt any GC/Channel or user)
- `*lockall` / `*stop lockall` (`*unlockall`)

💬 **DM COMMANDS & EXCEPTIONAL UNMUTE:**
- `*reply` / `*stop reply` (`*unreply`) / `*dmmsgs` / `*setdm <1-5> <msg>`
- `*mute` / `*stop mute` (`*unmute` — exceptional unmute in `*muteall` & `*mutegcall`)
- `*muteall` / `*stop muteall` (`*unmuteall`) ➔ Global mute for ALL DMs only (use `*unmute` to exempt any DM)
- `*lock` / `*stop lock` (`*unlock`)

🔥 **EXTRA & STATUS CONTROLS:**
- `*react all <emoji>` / `*stop all react` ➔ Auto-react to all messages in chat/channel
- `*spam <count> <text>` / `*stop spam` ➔ Flood-safe spammer
- `*alive` / `*ping` / `*save` / `*status` / `*stopall` (`*stop all`)
💡 *Add `@username` or `-100chatid` at the end of commands to control any chat remotely.*"""


# =====================================================================
# EVENT HANDLER FACTORY (STRICTLY ISOLATED PER ACCOUNT)
# =====================================================================
def register_handlers(client, acc_id):
    def is_self_out(e):
        if not e.out:
            return False
        my_id = MY_IDS.get(acc_id)
        if my_id and e.sender_id and e.sender_id != my_id:
            return False
        return True

    @client.on(events.NewMessage(outgoing=True))
    @client.on(events.MessageEdited(outgoing=True))
    async def on_cmd(e):
        if not is_self_out(e):
            return

        global GC_REPLIES, DM_REPLIES, NC_TITLES, PIN_REACTION
        st = get_acc_data(acc_id)
        txt = (e.raw_text or "").strip()
        cid = e.chat_id
        if cid is None:
            return

        if is_pin_action(e):
            asyncio.create_task(handle_pin_notification(client, acc_id, e))
            return

        # Interactive Step-by-Step 5-Name NC Setup Wizard
        wiz_key = (acc_id, cid)
        if wiz_key in NC_SETUP and not txt.startswith("*"):
            wiz = NC_SETUP[wiz_key]
            target_cid = wiz.get("target_cid", cid)
            lines = [l.strip() for l in (txt.split("\n") if "\n" in txt else txt.split("|")) if l.strip()]
            for l in (lines or [txt]):
                if len(wiz["names"]) < 5 and l:
                    wiz["names"].append(l)
            try:
                await e.delete()
            except Exception:
                pass

            if len(wiz["names"]) < 5:
                n = len(wiz["names"]) + 1
                saved = "\n".join([f" {i+1}. `{x}`" for i, x in enumerate(wiz["names"])])
                msg = f"📝 **[Auto-NC Step {n}/5 - Acc {acc_id}]**\nSaved ({len(wiz['names'])}/5):\n{saved}\n\n👉 **Send Name {n} of 5:**"
                try:
                    pm = await client.get_messages(cid, ids=wiz.get("pid")) if wiz.get("pid") else None
                    if pm:
                        await pm.edit(msg)
                    else:
                        wiz["pid"] = (await client.send_message(cid, msg)).id
                except Exception:
                    wiz["pid"] = (await client.send_message(cid, msg)).id
                return
            else:
                names = wiz["names"][:5]
                NC_TITLES[:] = names
                del NC_SETUP[wiz_key]
                start_nc(client, acc_id, target_cid, names)
                save_cfg()
                saved = "\n".join([f" {i+1}. `{x}`" for i, x in enumerate(names)])
                msg = f"🚀 **[Auto-NC Started on `{target_cid}` - Acc {acc_id}]**\n{saved}\n\nType `*stopnc` to stop."
                try:
                    pm = await client.get_messages(cid, ids=wiz.get("pid")) if wiz.get("pid") else None
                    if pm:
                        await pm.edit(msg)
                    else:
                        await client.send_message(cid, msg)
                except Exception:
                    await client.send_message(cid, msg)
                return

        # Live Custom Commands Execution (*addcmd triggers)
        if txt:
            parts_raw = txt.split(maxsplit=1)
            trig_check = parts_raw[0].lower()
            if trig_check in st["CUSTOM_CMDS"]:
                rem_arg = parts_raw[1].strip() if len(parts_raw) > 1 else ""
                target_cid, _ = await resolve_remote_chat(client, e, rem_arg)
                payload = st["CUSTOM_CMDS"][trig_check]
                if target_cid != cid:
                    await client.send_message(target_cid, payload)
                    return await fb(e, f"✅ Sent `{trig_check}` to `{target_cid}` [Acc {acc_id}].")
                else:
                    return await e.edit(payload)

        # Normal outgoing message auto-pin
        if not txt.startswith("*"):
            if e.action is None and should_auto_pin(acc_id, cid):
                asyncio.create_task(pin_own_message(client, acc_id, e))
            return

        c = txt[1:].strip()
        cl = c.lower()

        # LIVE SESSION STRING REPLACE (*set_session <1-5> <string>)
        sess_match = re.match(r"^set_session\s+(?:acc)?([1-5])\s+(.+)$", c, flags=re.IGNORECASE)
        if sess_match:
            if acc_id != 1:
                return await fb(e, "⚠️ **`*set_session` sirf Primary Account (Account 1) se chalega.**")
            target_aid = int(sess_match.group(1))
            new_sess = clean_session_str(sess_match.group(2))
            if len(new_sess) < 50:
                return await fb(e, "❌ **Invalid session string (too short).**")

            await e.edit(f"⏳ **Account {target_aid} ka session string verify aur update ho raha hai...**")
            conf = ACCOUNTS_BY_ID[target_aid]
            try:
                test_cl = TelegramClient(StringSession(new_sess), conf["api_id"], conf["api_hash"])
                await test_cl.connect()
                if not await test_cl.is_user_authorized():
                    await test_cl.disconnect()
                    return await fb(e, f"❌ **Account {target_aid} session string invalid ya expired hai.**", d=4)
                me = await test_cl.get_me()
                await test_cl.disconnect()

                conf["session"] = new_sess
                ACCOUNT_STATES[target_aid] = True
                ok, res = await start_account(target_aid, force_fresh=True)
                save_cfg()
                if ok:
                    return await fb(e, f"✅ **Account {target_aid} Session Replaced & Saved!**\n👤 `{me.first_name}` (`{me.id}`)\n💾 Restart par bhi yahi session chalega.", d=4)
                else:
                    return await fb(e, f"⚠️ Session saved, reconnect status: {res}", d=4)
            except Exception as exc:
                return await fb(e, f"❌ **Session Replace Error:** `{exc}`", d=4)

        # LIVE CUSTOM COMMANDS (*addcmd / *delcmd / *cmds)
        if cl.startswith("addcmd "):
            raw_pair = c[7:].strip()
            if "|" not in raw_pair:
                return await fb(e, "⚠️ **Usage:** `*addcmd *trigger | Reply message here`")
            t_part, r_part = raw_pair.split("|", 1)
            trig = t_part.strip().lower()
            rep_txt = r_part.strip()
            if not trig or not rep_txt:
                return await fb(e, "⚠️ **Trigger aur reply text dono likhein.**")
            if len(st["CUSTOM_CMDS"]) >= 30 and trig not in st["CUSTOM_CMDS"]:
                return await fb(e, "⚠️ **Max 30 custom commands per account allowed (RAM safety).**")
            st["CUSTOM_CMDS"][trig] = rep_txt
            save_cfg()
            return await fb(e, f"✅ **Custom Command `{trig}` Added [Acc {acc_id}]!**")

        if cl.startswith("delcmd "):
            trig = c[7:].strip().lower()
            if trig in st["CUSTOM_CMDS"]:
                del st["CUSTOM_CMDS"][trig]
                save_cfg()
                return await fb(e, f"🗑️ **Custom Command `{trig}` Deleted [Acc {acc_id}].**")
            return await fb(e, f"❌ **Command `{trig}` nahi mili.**")

        if cl == "cmds":
            if not st["CUSTOM_CMDS"]:
                return await fb(e, f"📭 **No custom commands on Account {acc_id}.**\nUse: `*addcmd *hi | Hello!`")
            lines = [f"⚡ **[CUSTOM COMMANDS - Account {acc_id}]**"]
            for k, v in st["CUSTOM_CMDS"].items():
                prev = (v[:40] + "...") if len(v) > 40 else v
                lines.append(f"• `{k}` ➔ {prev}")
            return await fb(e, "\n".join(lines), d=None)

        # ALIVE / PING / SAVE
        if cl in ("alive", "ping"):
            uptime = int(time.time() - START_TIME)
            hrs, rem = divmod(uptime, 3600)
            mins, secs = divmod(rem, 60)
            conn_cnt = sum(1 for cl_i in CLIENTS.values() if cl_i and cl_i.is_connected())
            hb_age = int(time.time() - LAST_HEARTBEAT.get(acc_id, START_TIME))
            return await fb(
                e,
                f"⚡ **Userbot Active [Account {acc_id}]**\n"
                f"⏱ Uptime: `{hrs}h {mins}m {secs}s`\n"
                f"👥 Connected Accounts: `{conn_cnt}/5`\n"
                f"💓 Last TG Ping: `{hb_age}s ago`\n"
                f"🔒 Isolation: `Per-Account Active`",
                d=None
            )

        if cl == "save":
            save_cfg(sync_tg=True)
            return await fb(e, "💾 **All settings & sessions saved to `settings.json` & Saved Messages!**")

        # 5-ACCOUNT ON/OFF COMMAND DISPATCHER
        if cl in ("accs", "acc status", "accounts", "account status", "acc list"):
            return await show_accounts_status(e)

        if cl in ("acc all on", "accs all on", "accounts all on"):
            return await toggle_all_accounts_cmd(e, True)

        if cl in ("acc all off", "accs all off", "accounts all off"):
            return await toggle_all_accounts_cmd(e, False)

        acc_match = re.match(r"^(?:acc|account|bot)\s*([1-5])\s+(on|off)$", cl)
        if not acc_match:
            acc_match = re.match(r"^(?:acc|account|bot)\s+(on|off)\s+([1-5])$", cl)
            if acc_match:
                state_str = acc_match.group(1)
                num_str = acc_match.group(2)
            else:
                num_str, state_str = None, None
        else:
            num_str = acc_match.group(1)
            state_str = acc_match.group(2)

        if num_str and state_str:
            return await toggle_account_cmd(e, int(num_str), (state_str == "on"))

        # Help
        if cl in ("help", "all commands", "all_commands", "commands"):
            return await fb(e, HELP, d=None)

        # 5 Group Auto-Reply View & Edit
        if cl in ("gcmsgs", "gc_msgs", "gc reply", "gcreplies", "gc replies"):
            list_txt = "\n".join([f"**{i+1}.** {m}" for i, m in enumerate(GC_REPLIES)])
            return await fb(e, f"👥 **[5 GROUP AUTO-REPLY MESSAGES]**\n{list_txt}\n\n✏️ Change: `*setgc <1-5> <new message>`", d=None)

        if cl.startswith("setgc"):
            parts = c.split(maxsplit=2)
            if len(parts) >= 3 and parts[1].isdigit() and 1 <= int(parts[1]) <= 5:
                idx = int(parts[1]) - 1
                GC_REPLIES[idx] = parts[2].strip()
                save_cfg()
                return await fb(e, f"✅ **Group Auto-Reply #{idx+1} updated:**\n`{GC_REPLIES[idx]}`")
            return await fb(e, "⚠️ **Usage:** `*setgc <1-5> <your custom reply message>`")

        # 5 DM Auto-Reply View & Edit
        if cl in ("dmmsgs", "dm_msgs", "dm reply", "dmreplies", "dm replies"):
            list_txt = "\n".join([f"**{i+1}.** {m}" for i, m in enumerate(DM_REPLIES)])
            return await fb(e, f"💬 **[5 DM AUTO-REPLY MESSAGES]**\n{list_txt}\n\n✏️ Change: `*setdm <1-5> <new message>`", d=None)

        if cl.startswith("setdm"):
            parts = c.split(maxsplit=2)
            if len(parts) >= 3 and parts[1].isdigit() and 1 <= int(parts[1]) <= 5:
                idx = int(parts[1]) - 1
                DM_REPLIES[idx] = parts[2].strip()
                save_cfg()
                return await fb(e, f"✅ **DM Auto-Reply #{idx+1} updated:**\n`{DM_REPLIES[idx]}`")
            return await fb(e, "⚠️ **Usage:** `*setdm <1-5> <your custom reply message>`")

        # Stop All in target/current chat (for this account)
        if cl.startswith(("stopall", "stop all", "stopchat", "stop chat", "clearall", "clear all")):
            rem_arg = c.split(maxsplit=1)[1] if len(c.split(maxsplit=1)) > 1 and c.split(maxsplit=1)[1].lower() not in ("all", "chat") else ""
            target_cid, _ = await resolve_remote_chat(client, e, rem_arg)
            stop_nc_task(acc_id, target_cid)
            st["REPLY_CHATS"].discard(target_cid)
            remove_from_id_set(target_cid, st["MUTE_CHATS"])
            remove_from_id_set(target_cid, st["LOCK_CHATS"])
            st["DEL_NAME_CHATS"].discard(target_cid)
            st["PIN_CHATS"].discard(target_cid)
            st["PIN_DEL_CHATS"].discard(target_cid)
            st["PIN_EXEMPTS"].discard(target_cid)
            st["GC_LOCK"].pop(target_cid, None)
            st["REACT_ALL_CHATS"].pop(str(target_cid), None)
            st["REACT_TARGETS"].pop(str(target_cid), None)
            for dic in (st["T_REPLY"], st["T_CUSTOM"], st["T_MUTE"], st["T_LOCK"], st["T_NC_R"], st["T_NC_M"], st["T_NC_L"], st["T_DELNAME"]):
                dic.pop(target_cid, None)
            sp_key = (acc_id, target_cid)
            if sp_key in SPAM_TASKS:
                SPAM_TASKS[sp_key].cancel()
                SPAM_TASKS.pop(sp_key, None)
            save_cfg()
            return await fb(e, f"🛑 **All features & target rules stopped on `{target_cid}` [Acc {acc_id}].**")

        # Stop Continuous NC
        if cl.startswith(("stopnc", "stop_nc", "stop nc", "ncstop", "nc off", "nc stop", "unnc")):
            rem = re.sub(r"^(?:stopnc|stop_nc|stop\s+nc|ncstop|nc\s+off|nc\s+stop|unnc)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            stop_nc_task(acc_id, target_cid)
            save_cfg()
            return await fb(e, f"🛑 **Continuous NC Stopped on `{target_cid}` [Acc {acc_id}].**")

        # Start Continuous NC
        if cl.startswith("nc") and not cl.startswith(("nc reply", "nc mute", "nc lock", "ncr", "ncm", "ncl")):
            sub_raw = c[2:].strip()
            target_cid, sub_arg = await resolve_remote_chat(client, e, sub_raw)
            if sub_arg.lower() in ("setup", "wizard", "add"):
                stop_nc_task(acc_id, target_cid)
                NC_SETUP[(acc_id, cid)] = {"names": [], "pid": e.id, "target_cid": target_cid}
                return await fb(e, f"📝 **[Auto-NC Setup for `{target_cid}` - Acc {acc_id}]** Send 5 names one by one (or separate with |).\n👉 **Send Name 1 of 5:**", d=None)

            raw = []
            if sub_arg:
                if "\n" in sub_arg:
                    raw = [x.strip() for x in sub_arg.split("\n") if x.strip()]
                elif "|" in sub_arg:
                    raw = [x.strip() for x in sub_arg.split("|") if x.strip()]
                elif "," in sub_arg:
                    raw = [x.strip() for x in sub_arg.split(",") if x.strip()]
                else:
                    raw = [sub_arg]

            if not raw:
                raw = list(NC_TITLES)

            if len(raw) >= 2:
                start_nc(client, acc_id, target_cid, raw)
                save_cfg()
                titles_display = "\n".join([f"• `{t}`" for t in raw])
                return await fb(e, f"🚀 **[Auto-NC Started on `{target_cid}` - Acc {acc_id}]**:\n{titles_display}")
            else:
                stop_nc_task(acc_id, target_cid)
                NC_SETUP[(acc_id, cid)] = {"names": raw, "pid": e.id, "target_cid": target_cid}
                return await fb(e, f"📝 **[Auto-NC Setup - Acc {acc_id}]** Send Name {len(raw)+1} of 5:", d=None)

        # Group Name Lock (*gc <name> / *stop gc)
        if cl.startswith("gc ") and not cl.startswith("gcmsgs"):
            target_cid, lock_title = await resolve_remote_chat(client, e, c[3:].strip())
            if not lock_title:
                return await fb(e, "⚠️ **Usage:** `*gc <Group Name>`")
            st["GC_LOCK"][target_cid] = lock_title
            save_cfg()
            await execute_title_change(client, acc_id, target_cid, lock_title)
            return await fb(e, f"🔒 **GC Name Locked to `{lock_title}` on `{target_cid}` [Acc {acc_id}].**")

        if cl.startswith("stop gc"):
            target_cid, _ = await resolve_remote_chat(client, e, c[7:].strip())
            st["GC_LOCK"].pop(target_cid, None)
            save_cfg()
            return await fb(e, f"🔓 **GC Name Lock OFF on `{target_cid}` [Acc {acc_id}].**")

        # Auto-React Commands (*target react, *stop target react, *react all, *stop all react)
        if cl.startswith("target react "):
            rem_full = c[13:].strip()
            parts = rem_full.split(maxsplit=1)
            emoji = parts[0].strip()
            rem_target = parts[1].strip() if len(parts) > 1 else ""
            if e.is_reply:
                rep = await e.get_reply_message()
                key = str(rep.sender_id or cid)
            elif rem_target:
                tcid, _ = await resolve_remote_chat(client, e, rem_target)
                key = str(tcid)
            else:
                key = str(cid)
            st["REACT_TARGETS"][key] = emoji
            save_cfg()
            return await fb(e, f"⚡ **Auto-React `{emoji}` ON for `{key}` [Acc {acc_id}].**")

        if cl.startswith("stop target react"):
            rem_target = c[17:].strip()
            if e.is_reply:
                rep = await e.get_reply_message()
                key = str(rep.sender_id or cid)
                st["REACT_TARGETS"].pop(key, None)
            elif rem_target:
                tcid, _ = await resolve_remote_chat(client, e, rem_target)
                st["REACT_TARGETS"].pop(str(tcid), None)
            else:
                st["REACT_TARGETS"].pop(str(cid), None)
            save_cfg()
            return await fb(e, f"🛑 **Target React OFF [Acc {acc_id}].**")

        if cl.startswith("react all "):
            rem_full = c[10:].strip()
            parts = rem_full.split(maxsplit=1)
            emoji = parts[0].strip()
            rem_target = parts[1].strip() if len(parts) > 1 else ""
            if rem_target:
                tcid, _ = await resolve_remote_chat(client, e, rem_target)
                st["REACT_ALL_CHATS"][str(tcid)] = emoji
                save_cfg()
                return await fb(e, f"🤣 **React-All `{emoji}` ON for `{tcid}` [Acc {acc_id}].**")
            st["REACT_ALL"] = emoji
            save_cfg()
            return await fb(e, f"🤣 **Global React-All `{emoji}` ON [Acc {acc_id}].**")

        if cl.startswith("stop all react"):
            rem_target = c[14:].strip()
            if rem_target:
                tcid, _ = await resolve_remote_chat(client, e, rem_target)
                st["REACT_ALL_CHATS"].pop(str(tcid), None)
                save_cfg()
                return await fb(e, f"🛑 **React-All OFF for `{tcid}` [Acc {acc_id}].**")
            st["REACT_ALL"] = ""
            st["REACT_ALL_CHATS"].clear()
            save_cfg()
            return await fb(e, f"🛑 **Global React-All OFF [Acc {acc_id}].**")

        # Spammer (*spam <count> <text> / *stop spam)
        if cl.startswith("spam "):
            parts = c[5:].strip().split(maxsplit=1)
            if len(parts) < 2 or not parts[0].isdigit():
                return await fb(e, "⚠️ **Usage:** `*spam <count> <text>`")
            cnt = min(int(parts[0]), 200)
            target_cid, sp_text = await resolve_remote_chat(client, e, parts[1])
            if not sp_text:
                return
            try:
                await e.delete()
            except Exception:
                pass
            sp_key = (acc_id, target_cid)
            if sp_key in SPAM_TASKS:
                SPAM_TASKS[sp_key].cancel()

            async def _spam_run():
                for _ in range(cnt):
                    try:
                        await client.send_message(target_cid, sp_text)
                        await asyncio.sleep(0.6)
                    except errors.FloodWaitError as fw:
                        await asyncio.sleep(fw.seconds + 1)
                    except asyncio.CancelledError:
                        break
                    except Exception:
                        break

            SPAM_TASKS[sp_key] = asyncio.create_task(_spam_run())
            return

        if cl.startswith("stop spam"):
            target_cid, _ = await resolve_remote_chat(client, e, c[9:].strip())
            sp_key = (acc_id, target_cid)
            if sp_key in SPAM_TASKS:
                SPAM_TASKS[sp_key].cancel()
                SPAM_TASKS.pop(sp_key, None)
            return await fb(e, f"🛑 **Spam Stopped on `{target_cid}` [Acc {acc_id}].**")

        # Global Pin Toggle
        if cl in ("pinall", "pin all"):
            st["PIN_ALL"] = True
            save_cfg()
            return await fb(e, f"📌 **Global Pin ON [Acc {acc_id}]**")

        if cl in ("stop pinall", "stop pin all", "unpinall", "pinall stop", "pinall off"):
            st["PIN_ALL"] = False
            save_cfg()
            return await fb(e, f"🛑 **Global Pin OFF [Acc {acc_id}]**")

        # Pin Exception
        if cl.startswith(("pin except", "pinexcept", "pin_except")):
            rem = re.sub(r"^(?:pin\s+except|pinexcept|pin_except)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["PIN_EXEMPTS"].add(target_cid)
            st["PIN_CHATS"].discard(target_cid)
            save_cfg()
            return await fb(e, f"🛡️ **Pin Exception ON on `{target_cid}` [Acc {acc_id}]**")

        if cl.startswith(("stop pin except", "stop pinexcept", "unpin except", "unpinexcept", "pin except off")):
            rem = re.sub(r"^(?:stop\s+pin\s+except|stop\s+pinexcept|unpin\s+except|unpinexcept|pin\s+except\s+off)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["PIN_EXEMPTS"].discard(target_cid)
            save_cfg()
            return await fb(e, f"🛑 **Pin Exception OFF on `{target_cid}` [Acc {acc_id}]**")

        # Pin Notification Deletion Controls
        if cl in ("pindelall", "pindel all", "delpinall", "delpin all"):
            st["PIN_DEL_ALL"] = True
            save_cfg()
            return await fb(e, f"🗑️ **Global Pin-Notification Delete ON [Acc {acc_id}]**")

        if cl in ("stop pindelall", "stop pindel all", "unpindelall", "pindelall off", "pindelall stop"):
            st["PIN_DEL_ALL"] = False
            save_cfg()
            return await fb(e, f"🛑 **Global Pin-Notification Delete OFF [Acc {acc_id}]**")

        if cl.startswith(("stop pindel", "stop_pindel", "unpindel", "pindel off", "pindel stop", "stop delpin")):
            rem = re.sub(r"^(?:stop\s+pindel|stop_pindel|unpindel|pindel\s+off|pindel\s+stop|stop\s+delpin)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["PIN_DEL_CHATS"].discard(target_cid)
            save_cfg()
            return await fb(e, f"🛑 **Pin Notification Delete OFF on `{target_cid}` [Acc {acc_id}]**")

        if cl.startswith(("pindel", "pindel on", "delpin", "delpin on")):
            rem = re.sub(r"^(?:pindel\s+on|pindel|delpin\s+on|delpin)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["PIN_DEL_CHATS"].add(target_cid)
            save_cfg()
            return await fb(e, f"✅ **Pin Notification Delete ON on `{target_cid}` [Acc {acc_id}]**")

        # Chat-Specific / Multi-Chat Pin Commands
        if cl.startswith(("stop pin", "unpin")):
            if cl in ("unpin", "stop pin"):
                return await toggle_pin(client, acc_id, e, "", is_stop=True)
            arg = c[8:].strip() if cl.startswith("stop pin") else c[5:].strip()
            return await toggle_pin(client, acc_id, e, arg, is_stop=True)

        if cl in ("pin", "pin on"):
            return await toggle_pin(client, acc_id, e, "", is_stop=False)

        if cl == "pin off":
            return await toggle_pin(client, acc_id, e, "", is_stop=True)

        if cl.startswith("pin ") and not cl.startswith(("pinall", "pin except", "pindel", "pinexcept")):
            arg = c[4:].strip()
            if arg.lower() == "on":
                return await toggle_pin(client, acc_id, e, "", is_stop=False)
            elif arg.lower() == "off":
                return await toggle_pin(client, acc_id, e, "", is_stop=True)
            return await toggle_pin(client, acc_id, e, arg, is_stop=False)

        # Target NC Stops
        if cl.startswith(("stop target nc reply", "stop nc reply", "untarget nc reply", "target nc stop reply", "stop target ncreply", "untarget ncreply")):
            return await toggle_target(client, acc_id, e, c.split("reply", 1)[1] if "reply" in c else "", st["T_NC_R"], "Target NC Reply", True)
        if cl.startswith(("stop target nc mute", "stop nc mute", "untarget nc mute", "target nc stop mute", "stop target ncmute", "untarget ncmute")):
            return await toggle_target(client, acc_id, e, c.split("mute", 1)[1] if "mute" in c else "", st["T_NC_M"], "Target NC Mute", True)
        if cl.startswith(("stop target nc lock", "stop nc lock", "untarget nc lock", "target nc stop lock", "stop target nclock", "untarget nclock")):
            return await toggle_target(client, acc_id, e, c.split("lock", 1)[1] if "lock" in c else "", st["T_NC_L"], "Target NC Lock", True)
        if cl.startswith(("stop target delname", "stop target del name", "untarget delname", "stop target ncdel", "untarget ncdel", "stop target name", "untarget target delname")):
            arg = c.split("delname", 1)[1] if "delname" in c else (c.split("name", 1)[1] if "name" in c else "")
            return await toggle_target(client, acc_id, e, arg, st["T_DELNAME"], "Target Auto-Delete Name Changes", True)

        # Target NC Starts
        if cl.startswith("target nc reply"):
            return await toggle_target(client, acc_id, e, c[15:], st["T_NC_R"], "Target NC Reply")
        if cl.startswith("target nc mute"):
            return await toggle_target(client, acc_id, e, c[14:], st["T_NC_M"], "Target NC Mute")
        if cl.startswith("target nc lock"):
            return await toggle_target(client, acc_id, e, c[14:], st["T_NC_L"], "Target NC Lock")
        if cl.startswith(("target delname", "target del name", "target delnc", "target ncdel", "target delete name")):
            arg = c.split("delname", 1)[1] if "delname" in c else (c.split("delnc", 1)[1] if "delnc" in c else c.split("name", 1)[1])
            return await toggle_target(client, acc_id, e, arg, st["T_DELNAME"], "Target Auto-Delete Name Changes")

        # Chat-Wide Auto-Delete for group title changes
        if cl.startswith(("stop delname", "stop del_name", "undelname", "delname off", "delnc off", "stop delncmsg", "stop deltitle")):
            rem = re.sub(r"^(?:stop\s+delname|stop\s+del_name|undelname|delname\s+off|delnc\s+off|stop\s+delncmsg|stop\s+deltitle)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["DEL_NAME_CHATS"].discard(target_cid)
            save_cfg()
            return await fb(e, f"🛑 **Auto-Delete Changed Name Messages OFF on `{target_cid}` [Acc {acc_id}]**")
        if cl.startswith(("delname", "del_name", "delncmsg", "autodelname", "deltitle", "delnames")):
            rem = re.sub(r"^(?:delname|del_name|delncmsg|autodelname|deltitle|delnames)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["DEL_NAME_CHATS"].add(target_cid)
            save_cfg()
            return await fb(e, f"✅ **Auto-Delete All Changed Name Messages ON on `{target_cid}` [Acc {acc_id}]**")

        # Target Messages Stops
        if cl.startswith(("stop target reply", "untarget reply", "target stop reply", "stop reply @")) or (cl.startswith("stop reply") and len(cl) > 10):
            return await toggle_target(client, acc_id, e, c.split("reply", 1)[1] if "reply" in c else "", st["T_REPLY"], "Target Reply", True)
        if cl.startswith(("stop target mute", "untarget mute", "target stop mute", "stop mute @")) or (cl.startswith("stop mute") and len(cl) > 9):
            return await toggle_target(client, acc_id, e, c.split("mute", 1)[1] if "mute" in c else "", st["T_MUTE"], "Target Mute", True)
        if cl.startswith(("stop target lock", "untarget lock", "target stop lock", "stop lock @")) or (cl.startswith("stop lock") and len(cl) > 9):
            return await toggle_target(client, acc_id, e, c.split("lock", 1)[1] if "lock" in c else "", st["T_LOCK"], "Target Lock", True)

        # Target Messages Starts
        if cl.startswith("target reply"):
            return await toggle_target(client, acc_id, e, c[12:], st["T_REPLY"], "Target Reply")
        if cl.startswith("target mute"):
            return await toggle_target(client, acc_id, e, c[11:], st["T_MUTE"], "Target Mute")
        if cl.startswith("target lock"):
            return await toggle_target(client, acc_id, e, c[11:], st["T_LOCK"], "Target Lock")

        # Command List 2: *target <custom_text> (reply) & *stop target
        if cl.startswith("target ") and not cl.startswith(("target nc", "target del", "target reply", "target mute", "target lock", "target react")):
            if not e.is_reply:
                return await fb(e, "⚠️ **User ke message par reply karke `*target <reply_text>` likhein.**")
            rep = await e.get_reply_message()
            if not rep or not rep.sender_id:
                return
            custom_txt = c[7:].strip()
            st["T_CUSTOM"].setdefault(cid, {})[rep.sender_id] = custom_txt
            save_cfg()
            return await fb(e, f"🎯 **Custom Auto-Reply Set for `{rep.sender_id}` [Acc {acc_id}].**")

        if cl == "stop target":
            if e.is_reply:
                rep = await e.get_reply_message()
                uid = rep.sender_id if rep else None
                if uid:
                    if cid in st["T_CUSTOM"]:
                        st["T_CUSTOM"][cid].pop(uid, None)
                    if cid in st["T_REPLY"]:
                        st["T_REPLY"][cid].discard(uid)
                    save_cfg()
                    return await fb(e, f"🛑 **Target Removed for `{uid}` [Acc {acc_id}].**")
            st["T_CUSTOM"].pop(cid, None)
            st["T_REPLY"].pop(cid, None)
            save_cfg()
            return await fb(e, f"🛑 **All Targets Cleared in this chat [Acc {acc_id}].**")

        # Group ReplyAll & Stop
        if cl.startswith(("stop replyall", "stop reply_all", "stopreplyall", "unreplyall", "replyall stop", "replyall off")):
            rem = re.sub(r"^(?:stop\s+replyall|stop\s+reply_all|stopreplyall|unreplyall|replyall\s+stop|replyall\s+off)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["REPLY_CHATS"].discard(target_cid)
            save_cfg()
            return await fb(e, f"🛑 GC **ReplyAll OFF on `{target_cid}` [Acc {acc_id}]**")
        if cl.startswith(("replyall", "reply_all")):
            rem = re.sub(r"^(?:replyall|reply_all)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["REPLY_CHATS"].add(target_cid)
            save_cfg()
            return await fb(e, f"✅ GC **ReplyAll ON on `{target_cid}` [Acc {acc_id}]**")

        # Global MuteGCAll & Stop (*mutegcall / *stop mutegcall / *unmutegcall)
        if cl in ("stop mutegcall", "stop mutegc all", "stop_mutegcall", "stopmutegcall", "unmutegcall", "unmutegc all", "mutegcall stop", "mutegcall off"):
            st["MUTE_GC_ALL"] = False
            st["GC_UNMUTE_EXEMPTS"].clear()
            save_cfg()
            return await fb(e, f"🔓 **Global Group/Channel MuteGCAll OFF [Acc {acc_id}]**")
        if cl in ("mutegcall", "mutegc all", "mute_gc_all"):
            st["MUTE_GC_ALL"] = True
            save_cfg()
            return await fb(e, f"🔒 **Global Group/Channel MuteGCAll ON [Acc {acc_id}]** (DMs safe; use `*unmute` to exempt any GC/Channel or user)")

        # Group MuteGC & Stop
        if cl.startswith(("stop mutegc", "stop mute_gc", "stopmutegc", "unmutegc", "mutegc stop", "mutegc off", "stop mutegroup")):
            rem = re.sub(r"^(?:stop\s+mutegc|stop\s+mute_gc|stopmutegc|unmutegc|mutegc\s+stop|mutegc\s+off|stop\s+mutegroup)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            remove_from_id_set(target_cid, st["MUTE_CHATS"])
            add_to_id_set(target_cid, st["GC_UNMUTE_EXEMPTS"])
            add_to_id_set(target_cid, st["UNMUTE_EXEMPTS"])
            save_cfg()
            return await fb(e, f"🛑 GC **MuteGC OFF & Exempted on `{target_cid}` [Acc {acc_id}]**")
        if cl.startswith(("mutegc", "mute_gc", "mutegroup")):
            rem = re.sub(r"^(?:mutegc|mute_gc|mutegroup)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            add_to_id_set(target_cid, st["MUTE_CHATS"])
            remove_from_id_set(target_cid, st["GC_UNMUTE_EXEMPTS"])
            remove_from_id_set(target_cid, st["UNMUTE_EXEMPTS"])
            save_cfg()
            return await fb(e, f"✅ GC **MuteGC ON on `{target_cid}` [Acc {acc_id}]**")

        # Group LockAll & Stop
        if cl.startswith(("stop lockall", "stop lock_all", "stoplockall", "unlockall", "lockall stop", "lockall off", "stop lockgroup")):
            rem = re.sub(r"^(?:stop\s+lockall|stop\s+lock_all|stoplockall|unlockall|lockall\s+stop|lockall\s+off|stop\s+lockgroup)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            remove_from_id_set(target_cid, st["LOCK_CHATS"])
            save_cfg()
            return await fb(e, f"🛑 GC **LockAll OFF on `{target_cid}` [Acc {acc_id}]**")
        if cl.startswith(("lockall", "lock_all", "lockgroup")):
            rem = re.sub(r"^(?:lockall|lock_all|lockgroup)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            add_to_id_set(target_cid, st["LOCK_CHATS"])
            remove_from_id_set(target_cid, st["GC_UNMUTE_EXEMPTS"])
            remove_from_id_set(target_cid, st["UNMUTE_EXEMPTS"])
            save_cfg()
            return await fb(e, f"🛡️ GC **LockAll ON on `{target_cid}` [Acc {acc_id}]**")

        # DM Reply & Stop
        if cl.startswith(("stop reply", "stop_reply", "stopreply", "unreply", "reply stop", "reply off")):
            rem = re.sub(r"^(?:stop\s+reply|stop_reply|stopreply|unreply|reply\s+stop|reply\s+off)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["REPLY_CHATS"].discard(target_cid)
            save_cfg()
            return await fb(e, f"🛑 DM **Reply OFF on `{target_cid}` [Acc {acc_id}]**")
        if cl == "reply" or cl.startswith("reply "):
            rem = c[5:].strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            st["REPLY_CHATS"].add(target_cid)
            save_cfg()
            return await fb(e, f"✅ DM **Reply ON on `{target_cid}` [Acc {acc_id}]**")

        # Exceptional Unmute (*unmute / *stop mute) — Works for replied user, @username/@chat/ID, OR current chat/DM
        if cl.startswith(("stop mute", "stop_mute", "stopmute", "unmute", "mute stop", "mute off")):
            rem = re.sub(r"^(?:stop\s+mute|stop_mute|stopmute|unmute|mute\s+stop|mute\s+off)", "", c, flags=re.IGNORECASE).strip()
            if e.is_reply:
                rep = await e.get_reply_message()
                if rep and rep.sender_id:
                    uid = rep.sender_id
                    for dic in (st["T_MUTE"], st["T_LOCK"], st["T_NC_M"], st["T_NC_L"]):
                        if cid in dic:
                            dic[cid].discard(uid)
                    add_to_id_set(uid, st["UNMUTE_EXEMPTS"])
                    add_to_id_set(uid, st["GC_UNMUTE_EXEMPTS"])
                    save_cfg()
                    return await fb(e, f"🔊 **Exceptional Unmute ON for user `{uid}` [Acc {acc_id}]** (Safe in MuteAll, MuteGCAll & LockAll)")
            if rem:
                t_users = await get_targets(client, e, rem)
                if t_users:
                    for u in t_users:
                        for dic in (st["T_MUTE"], st["T_LOCK"], st["T_NC_M"], st["T_NC_L"]):
                            if cid in dic:
                                dic[cid].discard(u.id)
                        remove_from_id_set(u.id, st["MUTE_CHATS"])
                        remove_from_id_set(u.id, st["LOCK_CHATS"])
                        add_to_id_set(u.id, st["UNMUTE_EXEMPTS"])
                        add_to_id_set(u.id, st["GC_UNMUTE_EXEMPTS"])
                    save_cfg()
                    return await fb(e, f"🔊 **Exceptional Unmute ON [Acc {acc_id}]:** " + ", ".join(uname(x) for x in t_users))

            remove_from_id_set(cid, st["MUTE_CHATS"])
            remove_from_id_set(cid, st["LOCK_CHATS"])
            add_to_id_set(cid, st["UNMUTE_EXEMPTS"])
            add_to_id_set(cid, st["GC_UNMUTE_EXEMPTS"])
            save_cfg()
            return await fb(e, f"🔊 **Exceptional Unmute ON for this chat/DM (`{cid}`) [Acc {acc_id}]**")

        # Mute (*mute)
        if cl == "mute" or cl.startswith("mute "):
            rem = c[4:].strip()
            if e.is_reply:
                rep = await e.get_reply_message()
                if rep and rep.sender_id:
                    uid = rep.sender_id
                    st["T_MUTE"].setdefault(cid, set()).add(uid)
                    remove_from_id_set(uid, st["UNMUTE_EXEMPTS"])
                    remove_from_id_set(uid, st["GC_UNMUTE_EXEMPTS"])
                    save_cfg()
                    return await fb(e, f"🔇 **User `{uid}` Muted [Acc {acc_id}]**")
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            add_to_id_set(target_cid, st["MUTE_CHATS"])
            remove_from_id_set(target_cid, st["UNMUTE_EXEMPTS"])
            remove_from_id_set(target_cid, st["GC_UNMUTE_EXEMPTS"])
            save_cfg()
            return await fb(e, f"✅ **Mute ON on `{target_cid}` [Acc {acc_id}]**")

        # Global DM-Only MuteAll & Stop (*muteall / *stop muteall / *unmuteall)
        if cl in ("stop muteall", "stop mute all", "stop_muteall", "stopmuteall", "unmuteall", "unmute all", "muteall stop", "muteall off"):
            st["MUTE_ALL"] = False
            st["UNMUTE_EXEMPTS"].clear()
            save_cfg()
            return await fb(e, f"🔓 **Global DM MuteAll OFF [Acc {acc_id}]**")
        if cl in ("muteall", "mute all", "mute_all"):
            st["MUTE_ALL"] = True
            save_cfg()
            return await fb(e, f"🔒 **Global DM MuteAll ON [Acc {acc_id}]** (Only DMs muted; GC/Channels safe; use `*unmute` to exempt any DM)")

        # DM Lock & Stop
        if cl.startswith(("stop lock", "stop_lock", "stoplock", "unlock", "lock stop", "lock off")):
            rem = re.sub(r"^(?:stop\s+lock|stop_lock|stoplock|unlock|lock\s+stop|lock\s+off)", "", c, flags=re.IGNORECASE).strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            remove_from_id_set(target_cid, st["LOCK_CHATS"])
            save_cfg()
            return await fb(e, f"🛑 **Lock OFF on `{target_cid}` [Acc {acc_id}]**")
        if cl == "lock" or cl.startswith("lock "):
            rem = c[4:].strip()
            target_cid, _ = await resolve_remote_chat(client, e, rem)
            add_to_id_set(target_cid, st["LOCK_CHATS"])
            remove_from_id_set(target_cid, st["UNMUTE_EXEMPTS"])
            remove_from_id_set(target_cid, st["GC_UNMUTE_EXEMPTS"])
            save_cfg()
            return await fb(e, f"🛡️ **Lock ON on `{target_cid}` [Acc {acc_id}]**")

        # Status Overview
        if cl == "status":
            is_exempt_now = is_in_id_set(cid, st["UNMUTE_EXEMPTS"]) or is_in_id_set(cid, st["GC_UNMUTE_EXEMPTS"])
            r = "🟢 ON" if cid in st["REPLY_CHATS"] else "🔴 OFF"
            m_active = (
                is_in_id_set(cid, st["MUTE_CHATS"])
                or (e.is_private and st["MUTE_ALL"] and not is_in_id_set(cid, st["UNMUTE_EXEMPTS"]))
                or ((e.is_group or e.is_channel) and st["MUTE_GC_ALL"] and not is_in_id_set(cid, st["GC_UNMUTE_EXEMPTS"]))
            )
            m = "🟢 ON" if m_active else "🔴 OFF"
            l = "🟢 ON" if is_in_id_set(cid, st["LOCK_CHATS"]) else "🔴 OFF"
            nc = "🟢 ON" if (acc_id, cid) in NC_TASKS else "🔴 OFF"
            gc_l = f"🟢 `{st['GC_LOCK'][cid]}`" if cid in st["GC_LOCK"] else "🔴 OFF"
            ex = " (Exempted)" if is_exempt_now else ""
            t_r_count = len(st["T_REPLY"].get(cid, set())) + len(st["T_CUSTOM"].get(cid, {}))
            t_m_count = len(st["T_MUTE"].get(cid, set()))
            t_l_count = len(st["T_LOCK"].get(cid, set()))
            t_del_count = len(st["T_DELNAME"].get(cid, set()))
            del_st = "🟢 ON" if (cid in st["DEL_NAME_CHATS"] or t_del_count > 0) else "🔴 OFF"
            pin_auto = "🟢 ON" if should_auto_pin(acc_id, cid) else "🔴 OFF"
            pin_glob = "🟢 ON" if st["PIN_ALL"] else "🔴 OFF"
            pin_exc = "🟢 YES" if cid in st["PIN_EXEMPTS"] else "🔴 NO"
            pindel_st = "🟢 ON" if (cid in st["PIN_DEL_CHATS"] or st["PIN_DEL_ALL"]) else "🔴 OFF"
            react_st = st["REACT_ALL_CHATS"].get(str(cid)) or st["REACT_ALL"] or "🔴 OFF"
            active_accs = [str(k) for k, v in ACCOUNT_STATES.items() if v]

            return await fb(
                e,
                f"⚙️ **CHAT STATUS (Account {acc_id} Only)**\n"
                f"• Continuous NC: {nc} | GC Lock: {gc_l}\n"
                f"• Auto-Reply: {r} | Mute: {m}{ex} (Targets: {t_m_count})\n"
                f"• Lock State: {l} (Targets: {t_l_count}) | Exempts: {len(st['UNMUTE_EXEMPTS'])}\n"
                f"• Auto-Del Name Msgs: {del_st} (Targets: {t_del_count})\n"
                f"• Global DM MuteAll: {'🟢 ON' if st['MUTE_ALL'] else '🔴 OFF'} | Global GC MuteGCAll: {'🟢 ON' if st['MUTE_GC_ALL'] else '🔴 OFF'}\n"
                f"• Target Replies: {t_r_count} | React All: {react_st}\n"
                f"📌 Auto Pin: {pin_auto} | Global Pin: {pin_glob} | Pin Exempt: {pin_exc}\n"
                f"🗑️ Pin Notif Delete: {pindel_st} | Custom Cmds: {len(st['CUSTOM_CMDS'])}\n"
                f"📱 Active Accounts: {', '.join(active_accs) if active_accs else 'None'} / 5",
                d=None
            )

    @client.on(events.NewMessage(incoming=True))
    @client.on(events.MessageEdited(incoming=True))
    async def on_incoming(e):
        if not ACCOUNT_STATES.get(acc_id, False) or e.out:
            return

        st = get_acc_data(acc_id)
        cid = e.chat_id
        sid = e.sender_id
        my_id = MY_IDS.get(acc_id)
        if cid is None or sid == my_id or sid in MY_IDS.values():
            return

        cache(e)

        action = getattr(e, "action", None)
        if action is not None:
            action_name = type(action).__name__
            if isinstance(action, MessageActionChatEditTitle) or action_name == "MessageActionChatEditTitle" or hasattr(action, "title"):
                target_hit = is_target_user(acc_id, cid, sid)
                chat_del = cid in st["DEL_NAME_CHATS"]
                if target_hit or chat_del:
                    try:
                        await e.delete()
                    except Exception:
                        pass
                    if target_hit and ((acc_id, cid) in NC_TASKS or cid in st["T_NC_L"] or cid in st["T_NC_M"]):
                        revert_title = NC_TITLES[0] if NC_TITLES else "🔥 ALPHA ZONE 🔥"
                        asyncio.create_task(execute_title_change(client, acc_id, cid, revert_title))
                if cid in st["GC_LOCK"]:
                    asyncio.create_task(execute_title_change(client, acc_id, cid, st["GC_LOCK"][cid]))
                return

            if is_pin_action(e):
                await handle_pin_notification(client, acc_id, e)
                return

        is_private = bool(e.is_private)
        is_gc_or_channel = bool(e.is_group or e.is_channel)

        is_user_exempt = is_in_id_set(sid, st["UNMUTE_EXEMPTS"]) or is_in_id_set(sid, st["GC_UNMUTE_EXEMPTS"])
        is_dm_exempt = is_in_id_set(cid, st["UNMUTE_EXEMPTS"]) or is_user_exempt
        is_gc_exempt = is_in_id_set(cid, st["GC_UNMUTE_EXEMPTS"]) or is_in_id_set(cid, st["UNMUTE_EXEMPTS"]) or is_user_exempt

        should_delete = False
        if not is_user_exempt:
            if cid in st["T_NC_L"] and sid in st["T_NC_L"][cid]:
                should_delete = True
            elif cid in st["T_NC_M"] and sid in st["T_NC_M"][cid]:
                should_delete = True
                asyncio.create_task(execute_title_change(client, acc_id, cid, f"🚫 MUTED: User {sid}"))
            elif cid in st["T_LOCK"] and sid in st["T_LOCK"][cid]:
                should_delete = True
            elif cid in st["T_MUTE"] and sid in st["T_MUTE"][cid]:
                should_delete = True

        if not should_delete:
            if is_private and not is_dm_exempt:
                if is_in_id_set(cid, st["LOCK_CHATS"]) or is_in_id_set(cid, st["MUTE_CHATS"]) or st["MUTE_ALL"]:
                    should_delete = True
            elif is_gc_or_channel and not is_gc_exempt:
                if is_in_id_set(cid, st["LOCK_CHATS"]) or is_in_id_set(cid, st["MUTE_CHATS"]) or st["MUTE_GC_ALL"]:
                    should_delete = True

        if should_delete:
            del_key = (acc_id, cid, e.id)
            if del_key not in RECENT_DELETED:
                RECENT_DELETED.add(del_key)
                if len(RECENT_DELETED) > 1500:
                    RECENT_DELETED.clear()
                try:
                    await e.delete()
                except Exception:
                    pass
            return

        if cid in st["T_NC_R"] and sid in st["T_NC_R"][cid]:
            try:
                mention = await get_mention(e)
                idx = GC_INDEX.get((acc_id, cid), 0)
                msg_text = GC_REPLIES[idx % len(GC_REPLIES)]
                GC_INDEX[(acc_id, cid)] = (idx + 1) % len(GC_REPLIES)
                await e.reply(f"🎯 {mention} {msg_text}", parse_mode="md")
                asyncio.create_task(execute_title_change(client, acc_id, cid, f"🎯 TARGET ALERT: {sid}"))
            except Exception:
                pass

        if cid in st["T_CUSTOM"] and sid in st["T_CUSTOM"][cid]:
            try:
                await e.reply(st["T_CUSTOM"][cid][sid])
            except Exception:
                pass

        is_chat_reply = cid in st["REPLY_CHATS"]
        is_target_reply = cid in st["T_REPLY"] and sid in st["T_REPLY"][cid]

        if is_chat_reply or is_target_reply:
            now = time.time()
            last_t = LAST_REP.get((acc_id, cid, sid), 0)
            if now - last_t < COOLDOWN:
                return
            LAST_REP[(acc_id, cid, sid)] = now

            try:
                mention = await get_mention(e)
                if e.is_private:
                    idx = DM_INDEX.get((acc_id, cid), 0)
                    msg_text = DM_REPLIES[idx % len(DM_REPLIES)]
                    DM_INDEX[(acc_id, cid)] = (idx + 1) % len(DM_REPLIES)
                else:
                    idx = GC_INDEX.get((acc_id, cid), 0)
                    msg_text = GC_REPLIES[idx % len(GC_REPLIES)]
                    GC_INDEX[(acc_id, cid)] = (idx + 1) % len(GC_REPLIES)
                try:
                    await e.reply(f"{mention} {msg_text}", parse_mode="md")
                except Exception:
                    await e.reply(f"{mention} {msg_text}", parse_mode=None)
            except Exception as exc:
                logging.error(f"Auto-reply exception in {cid}: {exc}")

        emoji = (
            st["REACT_TARGETS"].get(str(sid))
            or st["REACT_TARGETS"].get(str(cid))
            or st["REACT_ALL_CHATS"].get(str(cid))
            or st["REACT_ALL"]
        )
        if emoji:
            try:
                from telethon.tl.functions.messages import SendReactionRequest
                from telethon.tl.types import ReactionEmoji
                peer = e.input_chat if getattr(e, "input_chat", None) else cid
                await client(SendReactionRequest(
                    peer=peer,
                    msg_id=e.id,
                    reaction=[ReactionEmoji(emoticon=emoji)]
                ))
            except Exception:
                pass

    @client.on(events.ChatAction)
    async def on_chat_action(e):
        if not ACCOUNT_STATES.get(acc_id, False):
            return

        st = get_acc_data(acc_id)
        cid = e.chat_id
        if not cid:
            return

        is_name_change = bool(e.new_title or isinstance(getattr(e, "action", None), MessageActionChatEditTitle))
        if is_name_change:
            sid = getattr(e, "user_id", None) or getattr(e, "sender_id", None)
            target_hit = is_target_user(acc_id, cid, sid)
            chat_del = cid in st["DEL_NAME_CHATS"]
            if target_hit or chat_del:
                try:
                    await e.delete()
                except Exception:
                    pass
                if target_hit and ((acc_id, cid) in NC_TASKS or cid in st["T_NC_L"] or cid in st["T_NC_M"]):
                    revert_title = NC_TITLES[0] if NC_TITLES else "🔥 ALPHA ZONE 🔥"
                    asyncio.create_task(execute_title_change(client, acc_id, cid, revert_title))
            if cid in st["GC_LOCK"] and e.new_title != st["GC_LOCK"][cid]:
                asyncio.create_task(execute_title_change(client, acc_id, cid, st["GC_LOCK"][cid]))
            return

        if is_pin_action(e):
            target_msg = getattr(e, "action_message", None) or e
            await handle_pin_notification(client, acc_id, target_msg)


# =====================================================================
# BACKGROUND HEARTBEAT & MEMORY CLEANER (RENDER 512MB SAFE)
# =====================================================================
async def heartbeat_and_ram_worker():
    tick = 0
    while True:
        await asyncio.sleep(45)
        tick += 1
        try:
            await verify_all_sockets(force_catchup=False)
        except Exception as exc:
            logging.debug(f"Heartbeat loop warning: {exc}")
        if tick % 10 == 0:
            if len(LAST_REP) > 400:
                LAST_REP.clear()
            gc.collect()


# =====================================================================
# MAIN INITIALIZATION (RENDER & MOBILE COMPATIBLE)
# =====================================================================
async def main():
    global STOP_EVENT, RENDER_SERVER, MAIN_LOOP
    MAIN_LOOP = asyncio.get_running_loop()
    STOP_EVENT = asyncio.Event()
    load_cfg()

    print("\n" + "="*65)
    print("  ⚡ TELETHON 5-ACCOUNT USERBOT (SPLIT MUTEALL + MUTEGCALL)")
    print("  Per-Account Isolated • Saved Messages Backup • Render Ready")
    print("="*65)

    RENDER_SERVER = await start_render_health_server()
    await asyncio.sleep(1.5)

    if not any(ACCOUNT_STATES.values()):
        ACCOUNT_STATES[1] = True
        save_cfg(sync_tg=False)

    if ACCOUNT_STATES.get(1, True):
        ok1, res1 = await start_account(1, force_fresh=True)
        if ok1:
            await load_backup_from_tg()
            if CLIENTS.get(1):
                await sync_backup_to_tg()

    started_count = 1 if (CLIENTS.get(1) and CLIENTS[1].is_connected()) else 0
    for acc in ACCOUNTS_CONFIG:
        aid = acc["id"]
        if aid == 1:
            continue
        if ACCOUNT_STATES.get(aid, False):
            try:
                print(f"  👉 Starting Account {aid} ({acc['phone']})...")
                ok, res = await start_account(aid, force_fresh=True)
                if ok:
                    uinfo = USER_INFOS.get(aid, {})
                    print(f"     ✅ Connected as: {uinfo.get('name')} (ID: {uinfo.get('id')})")
                    started_count += 1
                else:
                    print(f"     ⚠️ Account {aid} status: {res}")
                await asyncio.sleep(1.2)
            except Exception as exc:
                print(f"     ❌ Error starting Account {aid}: {exc}")
        else:
            print(f"  💤 Account {aid} ({acc['phone']}) is OFF in settings.json. (Skipped)")

    asyncio.create_task(heartbeat_and_ram_worker())

    print("\n" + "="*65)
    print(f"  🚀 USERBOT RUNNING ({started_count} ACTIVE ACCOUNTS)")
    port_disp = os.environ.get('PORT', '10000')
    print(f"  🌐 Render Web Service Health Server: Port {port_disp}")
    print("="*65 + "\n")

    await STOP_EVENT.wait()


if __name__ == "__main__":
    while True:
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            def handle_signal():
                logging.info("Received termination signal. Exiting gracefully...")
                if STOP_EVENT and not STOP_EVENT.is_set():
                    STOP_EVENT.set()

            for sig in (signal.SIGINT, signal.SIGTERM):
                try:
                    loop.add_signal_handler(sig, handle_signal)
                except (NotImplementedError, AttributeError):
                    pass

            loop.run_until_complete(main())
            break
        except (KeyboardInterrupt, SystemExit):
            save_cfg(sync_tg=False)
            for aid, cl in list(CLIENTS.items()):
                try:
                    if cl.is_connected():
                        loop.run_until_complete(cl.disconnect())
                except Exception:
                    pass
            if RENDER_SERVER:
                try:
                    RENDER_SERVER.close()
                    loop.run_until_complete(RENDER_SERVER.wait_closed())
                except Exception:
                    pass
            break
        except BaseException as err:
            print(f"⚠️ Loop recovered from error: {err}", flush=True)
            time.sleep(3)
