import os
import gc
import sys
import json
import time
import asyncio
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from telethon import TelegramClient, events, functions, types
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError

# --- LOGGING (Minimal RAM & Instant Flush for Render Logs) ---
logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s - %(levelname)s - %(message)s",
    stream=sys.stdout
)
logger = logging.getLogger("Userbot5")

# --- SAFE CREDENTIALS PARSING (Empty Env Var Crash-Proof) ---
_raw_api_id = (os.environ.get("API_ID") or "").strip()
API_ID = int(_raw_api_id) if _raw_api_id.isdigit() else 2040
API_HASH = (os.environ.get("API_HASH") or "").strip() or "b18441a1ff607e10a989891a5462e627"

_raw_port = (os.environ.get("PORT") or "").strip()
PORT = int(_raw_port) if _raw_port.isdigit() else 10000

INITIAL_SESSIONS = {
    # PRIMARY ACCOUNT (Isse *set_session chalega & Saved Messages mein backup rahega)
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
    """Invisible Unicode spaces (U+3164, U+200B, etc.) aur whitespace hatata hai."""
    if not raw:
        return ""
    return raw.strip(" \n\r\t\u3164\u200b\ufeff")


# --- GLOBAL STATE (Per-Account Isolated) ---
STATE = {
    "sessions": {k: clean_session_str(v) for k, v in INITIAL_SESSIONS.items()},
    "accounts": {}
}

CLIENTS = {}
SPAM_TASKS = {}
SAVE_LOCK = None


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
# 1. INSTANT THREADED HEALTH SERVER (RENDER PORT BINDING & CRON-JOB)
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
        return


def start_web_server_thread():
    """Render port check fail na ho isliye startup par hi turant port bind karta hai."""
    try:
        server = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        print(f"🌐 Health server bound on 0.0.0.0:{PORT}", flush=True)
    except Exception as e:
        print(f"⚠️ Web server warning: {e}", flush=True)


# =====================================================================
# 2. PERMANENT SETTINGS & SESSIONS PERSISTENCE (TELEGRAM SAVED MESSAGES)
# =====================================================================

async def save_state():
    """Settings aur updated sessions ko Primary Account (acc1) ke Saved Messages mein save karta hai."""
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

                print("✅ Purani settings aur sessions Saved Messages se restore ho gayi!", flush=True)
                return
    except Exception as e:
        logger.error(f"Load state error: {e}")


# =====================================================================
# 3. SAFE NON-INTERACTIVE CLIENT CONNECTOR (NO EOFError CRASH)
# =====================================================================

async def connect_client_safe(slot: str, session_str: str):
    """Bina terminal input maange safely session connect aur verify karta hai."""
    cleaned = clean_session_str(session_str)
    if not cleaned:
        return None

    client = TelegramClient(
        StringSession(cleaned),
        API_ID,
        API_HASH,
        entity_cache_limit=50,
        flood_sleep_threshold=30,
        connection_retries=5,
        retry_delay=2
    )
    await client.connect()
    if not await client.is_user_authorized():
        await client.disconnect()
        print(f"⚠️ {slot}: Session unauthorized/expired (skipped without crashing).", flush=True)
        return None

    return client


# =====================================================================
# 4. HANDLERS REGISTRATION (PER-ACCOUNT ISOLATED)
# =====================================================================

def register_handlers(client: TelegramClient, slot: str):
    ensure_acc_state(slot)

    # ---------------- PRIMARY ACCOUNT ONLY: LIVE SESSION REPLACE ----------------
    if slot == "acc1":
        @client.on(events.NewMessage(outgoing=True, pattern=r"^\*set_session\s+(?:acc)?([1-5])\s+(.+)$"))
        async def cmd_set_session(event):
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

                old_client = CLIENTS.get(target_slot)
                if old_client:
                    try:
                        await old_client.disconnect()
                    except Exception:
                        pass
                    del old_client
                    gc.collect()

                CLIENTS[target_slot] = test_client
                register_handlers(test_client, target_slot)

                STATE["sessions"][target_slot] = new_sess
                await save_state()

                await event.edit(
                    f"✅ **{target_slot.upper()} Session Replaced & Saved!**\n"
                    f"👤 Account: `{me.first_name}` (`{me.id}`)\n"
                    f"💾 Render restart par bhi yahi session chalega."
                )
            except Exception as e:
                await event.edit(f"❌ Error: `{str(e)}`")

    # ---------------- BASIC & STATUS COMMANDS ----------------
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*(alive|ping)$"))
    async def cmd_alive(event):
        uptime = int(time.time() - START_TIME)
        hrs, rem = divmod(uptime, 3600)
        mins, secs = divmod(rem, 60)
        active_count = sum(1 for c in CLIENTS.values() if c and c.is_connected())
        await event.edit(
            f"⚡ **Userbot Active [{slot.upper()}]**\n"
            f"⏱ Uptime: `{hrs}h {mins}m {secs}s`\n"
            f"👥 Connected Accounts: `{active_count}/5`\n"
            f"💾 Auto-Save: `Enabled`"
        )

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*help$"))
    async def cmd_help(event):
        help_text = (
            f"**Commands ({slot.upper()})**\n"
            "• `*set_session acc2 <string>` — Primary se kisi bhi slot ka session badlein & save karein\n"
            "• `*muteall` / `*unmuteall` — Sabke messages auto-delete karein (apne chhodkar)\n"
            "• `*mute` / `*unmute` (reply) — Specific user mute karein\n"
            "• `*target <text>` (reply) / `*stop target` — Auto-reply target lagayein\n"
            "• `*target react <emoji>` (reply ya chat) / `*stop target react` — Auto-react\n"
            "• `*react all <emoji>` / `*stop all react` — Chat/Channel mein sab par react\n"
            "• `*gc <name>` / `*stop gc` — Group name lock karein\n"
            "• `*spam <count> <text>` / `*stop spam` — Spam chalayein/rokein\n"
            "• `*alive` / `*save` — Status aur manual backup"
        )
        await event.edit(help_text)

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*save$"))
    async def cmd_manual_save(event):
        await save_state()
        await event.edit("💾 Saari settings aur sessions Saved Messages mein backup ho gayi!")

    # ---------------- MUTEALL & INDIVIDUAL MUTE ----------------
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*muteall$"))
    async def cmd_muteall(event):
        cfg = ensure_acc_state(slot)
        cfg["muteall"] = True
        await save_state()
        await event.edit(f"🔇 **MuteAll ON** (`{slot}`)")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*unmuteall$"))
    async def cmd_unmuteall(event):
        cfg = ensure_acc_state(slot)
        cfg["muteall"] = False
        cfg["muted_users"].clear()
        await save_state()
        await event.edit(f"🔊 **MuteAll OFF** (`{slot}`)")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*mute$"))
    async def cmd_mute_user(event):
        if not event.is_reply:
            return await event.edit("❌ Kisi user ke message par reply karke `*mute` likhein.")
        reply = await event.get_reply_message()
        if not reply or not reply.sender_id:
            return
        cfg = ensure_acc_state(slot)
        if reply.sender_id not in cfg["muted_users"]:
            cfg["muted_users"].append(reply.sender_id)
            await save_state()
        await event.edit(f"🔇 User `{reply.sender_id}` muted on `{slot}`.")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*unmute$"))
    async def cmd_unmute_user(event):
        if not event.is_reply:
            return await event.edit("❌ Kisi user ke message par reply karke `*unmute` likhein.")
        reply = await event.get_reply_message()
        if not reply or not reply.sender_id:
            return
        cfg = ensure_acc_state(slot)
        if reply.sender_id in cfg["muted_users"]:
            cfg["muted_users"].remove(reply.sender_id)
            await save_state()
        await event.edit(f"🔊 User `{reply.sender_id}` unmuted on `{slot}`.")

    # ---------------- TARGET AUTO-REPLY ----------------
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+(?!react\b)(.+)$"))
    async def cmd_target_reply(event):
        if not event.is_reply:
            return await event.edit("❌ User ke message par reply karke `*target <reply_text>` likhein.")
        reply_text = event.pattern_match.group(1).strip()
        reply = await event.get_reply_message()
        if not reply or not reply.sender_id:
            return
        cfg = ensure_acc_state(slot)
        cfg["targets"][str(reply.sender_id)] = reply_text
        await save_state()
        await event.edit(f"🎯 Target auto-reply set for `{reply.sender_id}` on `{slot}`.")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target$"))
    async def cmd_stop_target(event):
        cfg = ensure_acc_state(slot)
        if event.is_reply:
            reply = await event.get_reply_message()
            uid = str(reply.sender_id) if reply else ""
            cfg["targets"].pop(uid, None)
            await save_state()
            return await event.edit(f"🛑 Target removed for `{uid}` on `{slot}`.")
        cfg["targets"].clear()
        await save_state()
        await event.edit(f"🛑 All targets cleared on `{slot}`.")

    # ---------------- AUTO-REACT (TARGET & ALL, INCLUDING UNJOINED CHANNELS) ----------------
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*target\s+react\s+(\S+)$"))
    async def cmd_target_react(event):
        emoji = event.pattern_match.group(1).strip()
        cfg = ensure_acc_state(slot)
        if event.is_reply:
            reply = await event.get_reply_message()
            key = str(reply.sender_id or event.chat_id)
        else:
            key = str(event.chat_id)
        cfg["react_targets"][key] = emoji
        await save_state()
        await event.edit(f"⚡ Auto-react `{emoji}` set on `{key}` (`{slot}`).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+target\s+react$"))
    async def cmd_stop_target_react(event):
        cfg = ensure_acc_state(slot)
        if event.is_reply:
            reply = await event.get_reply_message()
            key = str(reply.sender_id or event.chat_id)
            cfg["react_targets"].pop(key, None)
        else:
            cfg["react_targets"].pop(str(event.chat_id), None)
        await save_state()
        await event.edit(f"🛑 Target react stopped on `{slot}`.")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*react\s+all\s+(\S+)$"))
    async def cmd_react_all(event):
        emoji = event.pattern_match.group(1).strip()
        cfg = ensure_acc_state(slot)
        cfg["react_all"] = emoji
        await save_state()
        await event.edit(f"🔥 React-All `{emoji}` ON (`{slot}`).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+all\s+react$"))
    async def cmd_stop_react_all(event):
        cfg = ensure_acc_state(slot)
        cfg["react_all"] = ""
        await save_state()
        await event.edit(f"🛑 React-All OFF (`{slot}`).")

    # ---------------- GC NAME LOCK ----------------
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*gc\s+(.+)$"))
    async def cmd_gc_lock(event):
        title = event.pattern_match.group(1).strip()
        cid = str(event.chat_id)
        cfg = ensure_acc_state(slot)
        cfg["gc_lock"][cid] = title
        try:
            await client(functions.channels.EditTitleRequest(channel=event.chat_id, title=title))
        except Exception:
            try:
                await client(functions.messages.EditChatTitleRequest(chat_id=abs(event.chat_id), title=title))
            except Exception:
                pass
        await save_state()
        await event.edit(f"🔒 GC name locked to `{title}` (`{slot}`).")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+gc$"))
    async def cmd_stop_gc(event):
        cid = str(event.chat_id)
        cfg = ensure_acc_state(slot)
        cfg["gc_lock"].pop(cid, None)
        await save_state()
        await event.edit(f"🔓 GC lock removed (`{slot}`).")

    @client.on(events.ChatAction())
    async def on_gc_change(event):
        if not event.new_title:
            return
        cfg = ensure_acc_state(slot)
        locked_title = cfg["gc_lock"].get(str(event.chat_id))
        if locked_title and event.new_title != locked_title:
            try:
                await client(functions.channels.EditTitleRequest(channel=event.chat_id, title=locked_title))
            except Exception:
                try:
                    await client(functions.messages.EditChatTitleRequest(chat_id=abs(event.chat_id), title=locked_title))
                except Exception:
                    pass

    # ---------------- SPAM & STOP SPAM ----------------
    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*spam\s+(\d+)\s+(.+)$"))
    async def cmd_spam(event):
        count = min(int(event.pattern_match.group(1)), 200)
        text = event.pattern_match.group(2)
        try:
            await event.delete()
        except Exception:
            pass

        task_key = f"{slot}_{event.chat_id}"
        if task_key in SPAM_TASKS and not SPAM_TASKS[task_key].done():
            SPAM_TASKS[task_key].cancel()

        async def _spam_worker():
            for _ in range(count):
                try:
                    await client.send_message(event.chat_id, text)
                    await asyncio.sleep(0.6)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds + 1)
                except asyncio.CancelledError:
                    break
                except Exception:
                    break

        SPAM_TASKS[task_key] = asyncio.create_task(_spam_worker())

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\*stop\s+spam$"))
    async def cmd_stop_spam(event):
        task_key = f"{slot}_{event.chat_id}"
        if task_key in SPAM_TASKS and not SPAM_TASKS[task_key].done():
            SPAM_TASKS[task_key].cancel()
        await event.edit("🛑 Spam stopped.")

    # ---------------- INCOMING MESSAGE PROCESSOR ----------------
    @client.on(events.NewMessage(incoming=True))
    async def on_incoming(event):
        cfg = ensure_acc_state(slot)
        sender_id = event.sender_id
        chat_id = event.chat_id

        # 1. MuteAll / Muted User Delete
        if cfg["muteall"] or (sender_id and sender_id in cfg["muted_users"]):
            try:
                await event.delete()
                return
            except Exception:
                pass

        # 2. Target Auto-Reply
        if sender_id and str(sender_id) in cfg["targets"]:
            try:
                await event.reply(cfg["targets"][str(sender_id)])
            except FloodWaitError as fw:
                await asyncio.sleep(fw.seconds)
            except Exception:
                pass

        # 3. Auto-React
        emoji = (
            cfg["react_targets"].get(str(sender_id))
            or cfg["react_targets"].get(str(chat_id))
            or cfg["react_all"]
        )
        if emoji:
            try:
                peer = await event.get_input_chat() or chat_id
                await client(functions.messages.SendReactionRequest(
                    peer=peer,
                    msg_id=event.id,
                    reaction=[types.ReactionEmoji(emoticon=emoji)]
                ))
            except Exception:
                pass


# =====================================================================
# 5. MEMORY CLEANUP LOOP (RENDER 512MB SAFE)
# =====================================================================

async def ram_cleaner_loop():
    """Har 5 minute mein unused Telethon entity caches aur Python GC clean karta hai."""
    while True:
        await asyncio.sleep(300)
        for c in CLIENTS.values():
            if c and hasattr(c, "_entity_cache") and len(c._entity_cache) > 100:
                c._entity_cache.clear()
        gc.collect()


# =====================================================================
# 6. MAIN BOOTSTRAP
# =====================================================================

async def main():
    # Step 1: Primary Account (acc1) safely connect karein
    acc1_sess = clean_session_str(STATE["sessions"].get("acc1", ""))
    if acc1_sess:
        try:
            c1 = await connect_client_safe("acc1", acc1_sess)
            if c1:
                CLIENTS["acc1"] = c1
                register_handlers(c1, "acc1")
                print("✅ Primary account (acc1) connected!", flush=True)

                # Step 2: Saved Messages se purani settings aur replaced sessions load karein
                await load_state()

                # Agar acc1 ka session Saved Messages mein update hua tha toh reconnect karein
                restored_acc1 = clean_session_str(STATE["sessions"].get("acc1", ""))
                if restored_acc1 and restored_acc1 != acc1_sess:
                    new_c1 = await connect_client_safe("acc1", restored_acc1)
                    if new_c1:
                        await c1.disconnect()
                        CLIENTS["acc1"] = new_c1
                        register_handlers(new_c1, "acc1")
                        print("✅ Primary account (acc1) restored from Saved Messages!", flush=True)
        except Exception as e:
            print(f"❌ Primary account (acc1) error: {e}", flush=True)

    # Step 3: Baaki 4 accounts (acc2 - acc5) safely start karein (ek fail ho toh baaki na rukein)
    for slot in ["acc2", "acc3", "acc4", "acc5"]:
        sess = clean_session_str(STATE["sessions"].get(slot, ""))
        if not sess:
            continue
        try:
            client = await connect_client_safe(slot, sess)
            if client:
                CLIENTS[slot] = client
                register_handlers(client, slot)
                print(f"✅ {slot} connected!", flush=True)
        except Exception as e:
            print(f"❌ {slot} start failed: {e}", flush=True)

    # Step 4: RAM cleaner background task start karein
    asyncio.create_task(ram_cleaner_loop())
    print("🚀 Boot complete! Waiting for commands...", flush=True)

    while True:
        await asyncio.sleep(60)


if __name__ == "__main__":
    # Render port check ko 1 second ke andar satisfy karne ke liye sabse pehle server bind karein
    start_web_server_thread()

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        pass
