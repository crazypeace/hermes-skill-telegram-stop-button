"""
诊断 ReplyKeyboardMarkup 在 Telegram 群组中不显示的问题。
使用方法：在 terminal 中执行：
  HERMES_SESSION_CHAT_ID=<id> HERMES_SESSION_THREAD_ID=<tid> \\
  /usr/local/lib/hermes-agent/venv/bin/python <path_to_this_script>

依赖：python-telegram-bot, httpx (hermes venv 中已安装)
"""
import os
import json
from pathlib import Path
from telegram import Bot, ReplyKeyboardMarkup, KeyboardButton
import asyncio

chat_id = int(os.environ.get('HERMES_SESSION_CHAT_ID', 0))
thread_id = int(os.environ.get('HERMES_SESSION_THREAD_ID', 0))

token = None
for line in Path('/root/.hermes/.env').read_text().splitlines():
    parts = line.split('=', 1)
    if len(parts) == 2 and parts[0].strip() == 'TELEGRAM_BOT_TOKEN' and parts[1].strip():
        token = parts[1].strip()
        break
if not token:
    raise SystemExit('No TELEGRAM_BOT_TOKEN found in .env')

bot = Bot(token)

keyboard = ReplyKeyboardMarkup(
    [[KeyboardButton('/stop')]],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder='输入消息或点击按钮...'
)

async def diagnose():
    print("=" * 50)
    print("Telegram ReplyKeyboardMarkup 诊断")
    print("=" * 50)

    # 1. Bot info
    me = await bot.get_me()
    print(f"\n[1] Bot: @{me.username} (id={me.id})")
    print(f"    can_join_groups: {me.can_join_groups}")
    print(f"    can_read_all_group_messages: {me.can_read_all_group_messages}")
    if not me.can_read_all_group_messages:
        print("    ⚠️  Privacy Mode ON — 用户可能看不到键盘，去 @BotFather /setprivacy 关闭")

    # 2. Chat info
    if chat_id:
        try:
            chat = await bot.get_chat(chat_id)
            print(f"\n[2] Chat: {chat.title} (id={chat.id}, type={chat.type})")
            member = await bot.get_chat_member(chat_id, me.id)
            print(f"    Bot status: {member.status}")
        except Exception as e:
            print(f"\n[2] Chat error: {e}")

    # 3. Send test keyboards
    print(f"\n[3] 发送测试键盘...")

    # Test A: to topic
    if chat_id and thread_id:
        try:
            msg = await bot.send_message(
                chat_id=chat_id,
                message_thread_id=thread_id,
                text="⏹ 键盘测试 (当前 topic)",
                reply_markup=keyboard,
            )
            print(f"    ✅ Topic {thread_id}: message_id={msg.message_id}")
        except Exception as e:
            print(f"    ❌ Topic {thread_id}: {e}")

    # Test B: to General (no thread_id)
    if chat_id:
        try:
            msg = await bot.send_message(
                chat_id=chat_id,
                text="⏹ 键盘测试 (General topic)",
                reply_markup=keyboard,
            )
            print(f"    ✅ General: message_id={msg.message_id}")
        except Exception as e:
            print(f"    ❌ General: {e}")

    # Test C: raw API
    print(f"\n[4] Raw API 测试...")
    import httpx
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id or 391932510,
        "text": "⏹ 键盘测试 (raw API)",
        "reply_markup": {
            "keyboard": [[{"text": "/stop"}]],
            "resize_keyboard": True,
            "one_time_keyboard": False,
        }
    }
    if thread_id:
        payload["message_thread_id"] = thread_id

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, json=payload)
        data = resp.json()
        print(f"    ok: {data.get('ok')}")
        if data.get('ok'):
            print(f"    message_id: {data['result']['message_id']}")
            print(f"    reply_markup in response: {'reply_markup' in data['result']}")
        else:
            print(f"    error: {json.dumps(data, indent=2)}")

    print(f"\n{'=' * 50}")
    print("诊断完成。如果键盘仍然不显示：")
    print("  1. 检查 Privacy Mode（步骤 1）")
    print("  2. 重启 Telegram 客户端")
    print("  3. 先在私聊中与 bot 交互一次，再回群组")
    print("=" * 50)

asyncio.run(diagnose())
