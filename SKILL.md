---
name: telegram-persistent-stop-button
description: "Add a persistent /stop button to Telegram chats — private, group, and forum groups with topics."
version: 3.0.0
author: Hermes Agent
tags: [telegram, bot, keyboard, button, stop, reply-keyboard, forum, group]
metadata:
  hermes:
    tags: [telegram, bot, keyboard, button, stop]
---

# Telegram 持久 /stop 按钮

在 Telegram 私聊、群组、带 topic 的群组（forum）底部添加或移除常驻 `/stop` 按钮。

## 触发方式

用户说"装 stop button"、"打开按钮键盘"、"安装 /stop 按钮"等 → 执行 `打开键盘`。
用户说"关掉键盘"、"移除按钮"、"关闭 stop button"等 → 执行 `关闭键盘`。

## 如何获取目标 chat_id 和 thread_id

**⚠️ 不要使用 `HERMES_SESSION_CHAT_ID` / `HERMES_SESSION_THREAD_ID` 环境变量！** 这些变量经常是旧 session 的残留数据，不可信。

**正确方法：从 `channel_directory.json` 查找。**

1. 从系统提示的 session context 获取当前对话的 group 名称和 thread 编号：
   - session context 里有 `Source: Telegram (group: <name>, thread: <id>)`
2. 读取 `~/.hermes/channel_directory.json`，匹配 group 名称和 thread_id：
   ```bash
   cat ~/.hermes/channel_directory.json
   ```
   查找 `"name": "<group_name> / topic <thread_id>"` 条目，取其 `"id"` 字段（格式为 `chat_id:thread_id`）。
3. 也可以用 `send_message(action='list')` 查看所有可用目标作为交叉验证。

**示例：** session context 显示 `group: test-3, thread: 8`，在 channel_directory.json 中找到：
```json
{
  "id": "-1003897274341:8",
  "name": "test-3 / topic 8",
  "type": "group",
  "thread_id": "8"
}
```
则 `chat_id = -1003897274341`，`thread_id = 8`。

## 打开键盘

脚本路径：`/tmp/send_stop_auto.py`（如果不存在则创建）

```python
import json
from pathlib import Path
from telegram import Bot, ReplyKeyboardMarkup, KeyboardButton
import asyncio

# ===== 从 channel_directory.json 获取正确的 chat_id 和 thread_id =====
# 请在生成脚本时替换下面的值（从 channel_directory.json 查到的）
chat_id = <CHAT_ID>       # 例如 -1003897274341
thread_id = <THREAD_ID>    # 例如 8

# Token 不在环境变量中，需从 .env 读取
token = None
for line in Path('/root/.hermes/.env').read_text().splitlines():
    parts = line.split('=', 1)
    if len(parts) == 2 and parts[0].strip() == 'TELEGRAM_BOT_TOKEN' and parts[1].strip():
        token = parts[1].strip()
        break
if not token:
    raise SystemExit('No TELEGRAM_BOT_TOKEN')

bot = Bot(token)

keyboard = ReplyKeyboardMarkup(
    [[KeyboardButton('/stop')]],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder='输入消息或点击按钮...'
)

async def main():
    msg = await bot.send_message(
        chat_id=chat_id,
        message_thread_id=thread_id,
        text='已附带常驻 /stop 按钮键盘',
        reply_markup=keyboard,
    )
    print(f'SENT {msg.message_id} to chat={chat_id} thread={thread_id}')

asyncio.run(main())
```

**重要：** 每次生成脚本时，必须先读取 `channel_directory.json` 确定 chat_id 和 thread_id，再填入脚本。不要使用环境变量。

执行：```bash
/usr/local/lib/hermes-agent/venv/bin/python /tmp/send_stop_auto.py
```

## 关闭键盘

脚本路径：`/tmp/remove_keyboard.py`（如果不存在则创建）

```python
from pathlib import Path
from telegram import Bot, ReplyKeyboardRemove
import asyncio

# ===== 从 channel_directory.json 获取正确的 chat_id 和 thread_id =====
chat_id = <CHAT_ID>
thread_id = <THREAD_ID>

token = None
for line in Path('/root/.hermes/.env').read_text().splitlines():
    parts = line.split('=', 1)
    if len(parts) == 2 and parts[0].strip() == 'TELEGRAM_BOT_TOKEN' and parts[1].strip():
        token = parts[1].strip()
        break

bot = Bot(token)

async def main():
    msg = await bot.send_message(
        chat_id=chat_id,
        message_thread_id=thread_id,
        text='键盘已关闭',
        reply_markup=ReplyKeyboardRemove(),
    )
    print(f'REMOVED {msg.message_id}')

asyncio.run(main())
```

执行：```bash
/usr/local/lib/hermes-agent/venv/bin/python /tmp/remove_keyboard.py
```

## 诊断工具

如果键盘发送成功但用户看不到，运行诊断脚本：
```bash
/usr/local/lib/hermes-agent/venv/bin/python /root/.hermes/skills/telegram-persistent-stop-button/scripts/diagnose_keyboard.py
```
输出包含 Privacy Mode 状态、chat 权限、多场景发送测试和 raw API 验证。

## 关键技术细节

- **Python 路径**：必须用 `/usr/local/lib/hermes-agent/venv/bin/python`，系统 python3 没有 `python-telegram-bot`
- **Token 来源**：`TELEGRAM_BOT_TOKEN` 不在 env 中，需从 `/root/.hermes/.env` 读取。读取时用 `split('=', 1)` 而非 `startswith('TELEGRAM_BOT_TOKEN=...')`，因为 `.env` 中可能有注释行（`# TELEGRAM_BOT_TOKEN=...`）排在真实行前面
- **⚠️ 环境变量不可信**：`HERMES_SESSION_CHAT_ID` 和 `HERMES_SESSION_THREAD_ID` 经常是旧 session 残留数据，必须从 `channel_directory.json` 查找
- **Forum 支持**：`message_thread_id` 必须传，否则消息发到群的 General topic 而非当前 topic
- **ReplyKeyboardRemove**：关闭键盘用这个，不是发空键盘
- **Hermes /stop 命令**：`commands.py` 已定义 `CommandDef("stop", ...)`，点击按钮后 gateway 会自动处理，不需要额外实现 stop 逻辑
- **API 响应回显**：`reply_markup` 字段 **不会** 出现在 `sendMessage` 响应中（仅 `InlineKeyboardMarkup` 会回显）。这是正常的，不代表键盘没发送成功

## 常见坑与排查

### 键盘发送成功但用户看不到

症状：`sendMessage` 返回 200 + message_id，但用户看不到底部键盘。

排查步骤（按顺序）：
1. **检查 Privacy Mode**：`bot.get_me()` → `can_read_all_group_messages`。如果是 `False`，bot 处于 Privacy Mode。在群组中，只有与 bot 互动过的用户才能看到键盘。解决方案：去 @BotFather 关闭 Privacy Mode（`/setprivacy` → Disable）
2. **测试 DM**：先发到用户私聊（chat_id 直接用用户 ID），确认键盘在私聊中正常显示
3. **测试 General topic**：不传 `message_thread_id` 发到群组的 General topic，确认键盘在非 topic 环境下正常
4. **测试指定 topic**：传 `message_thread_id` 发到目标 topic
5. **用 raw API 验证**：用 `httpx` 直接调 `https://api.telegram.org/bot{token}/sendMessage`，打印完整响应，确认 `reply_markup` payload 结构正确

### Forum Topic 中 ReplyKeyboardMarkup 不显示

在 supergroup forum 中，`ReplyKeyboardMarkup` 在特定 topic 中可能不显示。可能原因：
- Privacy Mode + 该用户未与 bot 交互过
- Telegram 客户端 bug（尝试重启客户端）
- 需要先在 General topic 中发送键盘，让用户"激活"与 bot 的交互

### Token 读取脚本 bug

```python
# ❌ 错误写法 — 如果 .env 中有 "# TELEGRAM_BOT_TOKEN=xxx" 排在前面会匹配到注释行
if line.startswith('TELEGRAM_BOT_TOKEN=***    token = line.split('=', 1)[1].strip()

# ✅ 正确写法 — 先 split 再检查 key
parts = line.split('=', 1)
if len(parts) == 2 and parts[0].strip() == 'TELEGRAM_BOT_TOKEN' and parts[1].strip():
    token = parts[1].strip()
```

## 已验证的发送记录

- `SENT 80` — 打开键盘（chat=-1003517913540 thread=3）
- `REMOVED 84` — 关闭键盘
- `SENT 88` — 再次打开键盘
- `SENT 93-96` — 重新发送（含 DM + General topic 测试）
- `SENT 20` — 打开键盘（chat=-1003897274341 thread=8，test-3 topic 8）
