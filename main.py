import os
import gc
import json
import time
import asyncio
import logging
from aiohttp import web
from telethon import TelegramClient, events, functions, types
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError

# --- LOGGING (Minimal RAM footprint) ---
logging.basicConfig(level=logging.WARNING, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("Userbot5")

# --- CONFIGURATION & CREDENTIALS ---
# Apne API_ID, API_HASH aur initial 5 Session Strings yahan ya Render Env Vars mein daalein
API_ID = int(os.environ.get("API_ID", 12345678))
API_HASH = os.environ.get("API_HASH", "your_api_hash_here")

INITIAL_SESSIONS = {
    "acc1": os.environ.get("SESSION_1", ""),  # PRIMARY ACCOUNT (Isse *set_session chalega & Saved Messages mein backup rahega)
    "acc2": os.environ.get("SESSION_2", ""),
    "acc3": os.environ.get("SESSION_3", ""),
    "acc4": os.environ.get("SESSION_4", ""),
    "acc5": os.environ.get("SESSION_5", ""),
}

PORT = int(os.environ.get("PORT", 10000))
BACKUP_TAG = "#USERBOT_5_STATE_BACKUP"
START_TIME = time.time()

# --- GLOBAL STATE (Har account ka isolated data taaki cross-account leak na ho) ---
# Structure:
# {
#   "sessions": {"acc1": "...", "acc2": "..."},
#   "accounts": {
#       "acc1": {
#           "muteall": False,
#           "muted_users": [],
#           "targets": {},          # {"user_id": "reply_text"}
#           "react_targets": {},    # {"user_id_or_chat": "🔥"}
#           "react_all": "",        # "❤️" ya "" (off)
#           "gc_lock": {}           # {"chat_id": "locked_title"}
#       }, ...
#   }
# }
STATE = {
    "sessions": dict(INITIAL_SESSIONS),
    "accounts": {}
}

CLIENTS = {}          # {"acc1": TelegramClient, ...}
SPAM_TASKS = {}       # {"acc1_chatid": asyncio.Task}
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
# 1. PERMANENT SETTINGS & SESSIONS PERSISTENCE (TELEGRAM SAVED MESSAGES)
# =====================================================================

async def save_state():
    """Saari settings aur updated session strings ko Primary Account ke Saved Messages mein save karta hai."""
    primary = CLIENTS.get("acc1")
    if not primary or not primary.is_connected():
        return

    async with SAVE_LOCK:
        try:
            compact_json = json.dumps(STATE, separators=(",", ":"), ensure_ascii=False)
            payload = f"{BACKUP_TAG}\n```json\n{compact_json}\n```"

            # Telegram message limit 4096 chars check
            if len(payload) > 4050:
                # Agar bahut zyada purane targets bhar jayein toh trim karein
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
            await sent.pin(notify=False)
        except Exception as e:
            logger.error(f"Save state error: {e}")


async def load_state():
    """Render restart ya 15-min sleep ke baad Saved Messages se purani settings + sessions wapas laata hai."""
    primary = CLIENTS.get("acc1")
    if not primary or not primary.is_connected():
        return

    try:
        async for msg in primary.iter_messages("me", search=BACKUP_TAG, limit=1):
            if msg.text and "```json\n" in msg.text:
                raw = msg.text.split("```json\n", 1)[1].split("\n```", 1)[0]
                loaded = json.loads(raw)

                # Saved sessions merge karein (taaki *set_session se badle hue sessions wapas load hon)
                saved_sessions = loaded.get("sessions", {})
                for k, v in saved_sessions.items():
                    if v:
                        STATE["sessions"][k] = v

                # Saved account settings merge karein
                saved_accounts = loaded.get("accounts", {})
                for slot, cfg in saved_accounts.items():
                    base = ensure_acc_state(slot)
                    base.update(cfg)

                print("✅ Purani settings aur sessions Telegram Saved Messages se restore ho gayi!")
                return
    except Exception as e:
        logger.error(f"Load state error: {e}")


# =====================================================================
# 2. HANDLERS REGISTRATION (PER-ACCOUNT ISOLATED)
# =====================================================================

def register_handlers(client: TelegramClient, slot: str):
    """Har account ke liye isolated commands aur listeners attach karta hai."""
    ensure_acc_state(slot)

    # ---------------- PRIMARY ACCOUNT ONLY: LIVE SESSION REPLACE ----------------
    if slot == "acc1":
        @client.on(events.NewMessage(outgoing=True, pattern=r"^\*set_session\s+(acc[1-5])\s+(\S+)$"))
        async def cmd_set_session(event):
            target_slot = event.pattern_match.group(1).lower()
            new_sess = event.pattern_match.group(2).strip()

            await event.edit(f"⏳ `{target_slot}` ka session string update aur verify ho raha hai...")
            try:
                # Test new session first
                test_client = TelegramClient(
                    StringSession(new_sess),
                    API_ID,
                    API_HASH,
                    receive_updates=True,
                    entity_cache_limit=50
                )
                await test_client.connect()
                if not await test_client.is_user_authorized():
                    await test_client.disconnect()
                    await event.edit(f"❌ `{target_slot}` ke liye diya gaya session string invalid ya expired hai.")
                    return

                me = await test_client.get_me()

                # Purana client disconnect karke RAM free karein
                old_client = CLIENTS.get(target_slot)
                if old_client:
                    try:
                        await old_client.disconnect()
                    except Exception:
                        pass
                    del old_client
                    gc.collect()

                # Naya client active list mein daalein aur handlers lagayein
                CLIENTS[target_slot] = test_client
                register_handlers(test_client, target_slot)

                # State update aur Saved Messages mein permanent backup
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
            "• `*target react <emoji>` (reply) / `*stop target react` — User par auto-react\n"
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
        count = min(int(event.pattern_match.group(1)), 200)  # RAM safety cap
        text = event.pattern_match.group(2)
        await event.delete()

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

    # ---------------- INCOMING MESSAGE PROCESSOR (MUTE / TARGET / REACT) ----------------
    @client.on(events.NewMessage(incoming=True))
    async def on_incoming(event):
        cfg = ensure_acc_state(slot)
        sender_id = event.sender_id
        chat_id = event.chat_id

        # 1. MuteAll / Muted User Delete (Apne accounts ke messages safe rehte hain kyunki incoming=True hai)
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

        # 3. Auto-React (Target user, Target chat/unjoined channel, ya React All)
        emoji = (
            cfg["react_targets"].get(str(sender_id))
            or cfg["react_targets"].get(str(chat_id))
            or cfg["react_all"]
        )
        if emoji:
            try:
                await client(functions.messages.SendReactionRequest(
                    peer=chat_id,
                    msg_id=event.id,
                    reaction=[types.ReactionEmoji(emoticon=emoji)]
                ))
            except Exception:
                pass


# =====================================================================
# 3. MEMORY CLEANUP LOOP & CRON-JOB WEB SERVER (RENDER 512MB SAFE)
# =====================================================================

async def ram_cleaner_loop():
    """Har 5 minute mein unused Telethon entity caches aur Python GC clean karta hai."""
    while True:
        await asyncio.sleep(300)
        for c in CLIENTS.values():
            if c and hasattr(c, "_entity_cache"):
                # Cache ko chhota rakhein taaki RAM kabhi 150MB se upar na jaye
                if len(c._entity_cache) > 100:
                    c._entity_cache.clear()
        gc.collect()


async def health_check(request):
    """Cron-job.org ping ke liye lightweight HTTP endpoint."""
    return web.Response(text="OK - 5.py Userbot Running", status=200)


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"🌐 Web server listening on port {PORT}")


# =====================================================================
# 4. MAIN BOOTSTRAP
# =====================================================================

async def main():
    await start_web_server()

    # Step 1: Sabse pehle Primary Account (acc1) connect karein
    acc1_sess = STATE["sessions"].get("acc1", "").strip()
    if acc1_sess:
        c1 = TelegramClient(
            StringSession(acc1_sess),
            API_ID,
            API_HASH,
            entity_cache_limit=50,
            flood_sleep_threshold=30
        )
        await c1.start()
        CLIENTS["acc1"] = c1
        register_handlers(c1, "acc1")
        print("✅ Primary account (acc1) connected!")

        # Step 2: Saved Messages se purani settings aur replaced sessions load karein
        await load_state()

        # Agar acc1 ka session Saved Messages mein update hua tha toh reconnect karein
        restored_acc1 = STATE["sessions"].get("acc1", "").strip()
        if restored_acc1 and restored_acc1 != acc1_sess:
            await c1.disconnect()
            c1 = TelegramClient(StringSession(restored_acc1), API_ID, API_HASH, entity_cache_limit=50)
            await c1.start()
            CLIENTS["acc1"] = c1
            register_handlers(c1, "acc1")
    else:
        print("⚠️ Warning: SESSION_1 (Primary account) missing hai!")

    # Step 3: Baaki 4 accounts (acc2 - acc5) restored sessions ke saath start karein
    for slot in ["acc2", "acc3", "acc4", "acc5"]:
        sess = STATE["sessions"].get(slot, "").strip()
        if not sess:
            continue
        try:
            client = TelegramClient(
                StringSession(sess),
                API_ID,
                API_HASH,
                entity_cache_limit=50,
                flood_sleep_threshold=30
            )
            await client.start()
            CLIENTS[slot] = client
            register_handlers(client, slot)
            print(f"✅ {slot} connected!")
        except Exception as e:
            print(f"❌ {slot} start failed: {e}")

    # Step 4: RAM cleaner background task start karein
    asyncio.create_task(ram_cleaner_loop())
    print("🚀 Saare active bots aur auto-persistence ready hain!")

    # Sabhi active clients ko run rakhein
    while True:
        await asyncio.sleep(60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
