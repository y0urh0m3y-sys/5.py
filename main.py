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
        "api_id": 32657834,
        "api_hash": "33f16ce47db11ca3a9a9d54e5f9f4f9c",
        "phone": "+916296599646",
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
        "api_id": 37839576,
        "api_hash": "b46191fae5afa280f86197eb18fe3a18",
        "phone": "+918310384715",
        "session": "1BVtsOJcBu17g7yxmN3Pgny33Jwdc1dLAoQOeU_lziXEU6jBGIwlSwVph6_lPmOXPTi-9K3qA6HaSiIeiekW0zQ37zUPAGl9hI1yTTZ0mnyv0npZTaygrOunNtBZ7XgXFunqVbJfbepABApnJMdSg4J7loF33A9ZPQMbCohaBjC30ewWHDd01mA7SpdhD69Jcir3NP8mDMU89TJ_MaOQ2rTWnX7b9d5IwSivIa_zMopujOY6bAPUIJAvIi3hkJJY-yHLfEtj97OWq6dh23uZGVSOKBmeiJjJ6bWAYN9kHGs4RDIY3OuA-gjyHsSrWHlyBm6EvffP5uuqfbjHtQiEFOtaCVwWBXg0="
    },
    {
        "id": 4,
        "name": "Fourth Account",
        "api_id": 37417907,
        "api_hash": "d8dc35f1ad9e872a9d502145b26a9f18",
        "phone": "+919866377797",
        "session": "1BVtsOHABu1fba1ngqBUltmcvczZBg2eq9DAVjWEGh9i2bS_U6JfoF9zifptnjSn8nRSK_RlTST-GTX0gBEm0BTQLWWLf3JqslbDcGlLzsZowZiWaL0zwE5AshqgUNFIxN56FlAQDd0TY29Zzd4LnranOjC7TM0HObLwG7yiMXy4iTRsrYQ
