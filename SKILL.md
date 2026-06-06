---
name: telegram-persistent-stop-button
description: "Add a persistent /stop button to Telegram chats — private, group, and forum groups with topics."
version: 1.0.0
author: Hermes Agent
tags: [telegram, bot, keyboard, button, stop, reply-keyboard, forum, group]
metadata:
  hermes:
    tags: [telegram, bot, keyboard, button, stop]
---

# Telegram 持久 /stop 按钮

在 Telegram 私聊、群组、带 topic 的群组（forum）底部添加常驻 `/stop` 按钮。

## 背景知识

Telegram Bot API 提供三种按钮机制：

| 类型 | 位置 | 持久性 | Forum 支持 |
|------|------|--------|-----------|
| `ReplyKeyboardMarkup` | 聊天底部键盘 | ✅ 常驻 | ⚠️ 仅 all 视图 + 每 topic 单独发 |
| `InlineKeyboardMarkup` | 附在消息上 | ❌ 随消息 | ✅ |
| `MenuButtonCommands` | 输入框旁 ☰ | ✅ 常驻 | ❌ 仅私聊 |

## 实现方案（三合一）

### 1. Menu Button（☰ 菜单按钮）— 私聊专用

在私聊输入框旁显示 ☰，点击展开命令列表。

**代码位置：** `gateway/platforms/telegram.py` → `_post_startup()` / `connect()`

```python
from telegram import MenuButtonCommands
await self._bot.set_chat_menu_button(menu_button=Btn())
```

> ⚠️ `set_chat_menu_button` 只支持私聊，不支持群聊。`chat_id` 参数也仅限私聊 ID。
> python-telegram-bot 库中该方法没有 `scope` 参数，传 `scope` 会报错。

### 2. 命令列表过滤 — 控制菜单内容

默认显示所有命令。通过 `telegram.menu_commands` 配置过滤并控制顺序。

**配置：**
```yaml
telegram:
  menu_commands: "stop,help,new"  # 逗号分隔，顺序即显示顺序
```

**代码位置：** `gateway/platforms/telegram.py` 两处（启动注册 + forum 延迟注册）

```python
allow_list = self.config.extra.get("menu_commands", "")
if allow_list:
    allowed_ordered = [c.strip().lower().lstrip("/") for c in allow_list.split(",") if c.strip()]
    cmd_lookup = {n.lower(): (n, d) for n, d in menu_commands}
    menu_commands = [cmd_lookup[k] for k in allowed_ordered if k in cmd_lookup]
```

### 3. ReplyKeyboardMarkup（底部常驻键盘）— 私聊 + 群组 + Forum

**配置：**
```yaml
telegram:
  reply_keyboard: "🛑 /stop"  # 逗号分隔多个按钮
```

**核心逻辑：** 每个 chat/topic 只发送一次键盘。

```python
# 在 send() 方法中，第一个 chunk 前构建键盘
_reply_kb = None
_rk_key = f"{chat_id}:{thread_id}" if thread_id else chat_id
if i == 0 and _rk_key not in self._reply_keyboard_sent:
    rk_cfg = self.config.extra.get("reply_keyboard", "")
    if rk_cfg:
        from telegram import ReplyKeyboardMarkup, KeyboardButton
        buttons = [[KeyboardButton(b.strip())] for b in rk_cfg.split(",") if b.strip()]
        if buttons:
            _reply_kb = ReplyKeyboardMarkup(buttons, resize_keyboard=True, one_time_keyboard=False)
            self._reply_keyboard_sent.add(_rk_key)

# 传给 send_message
_send_kw = {}
if _reply_kb is not None:
    _send_kw["reply_markup"] = _reply_kb
```

**关键点：**
- `_reply_keyboard_sent` 是 `set`，存储已发送键盘的 key
- 私聊/普通群：key = `chat_id`
- Forum 群：key = `chat_id:thread_id`（每个 topic 独立）

## Forum 群的特殊处理

**问题：** Forum 群（`is_forum: true`）中 `ReplyKeyboardMarkup` 是群级别功能：
- 在 "all"（通用）视图可见
- 在各 topic 内**不可见**

**解决：** 每个 topic 单独发送一次键盘，用 `chat_id:thread_id` 作为追踪 key。

```python
# 关键：forum 群需要 per-topic 追踪
_rk_key = f"{chat_id}:{thread_id}" if thread_id else chat_id
```

这样键盘会出现在每个 topic 内部。

## 需要修改的文件

| 文件 | 改动 |
|------|------|
| `hermes_cli/config.py` | 添加 `menu_commands` 和 `reply_keyboard` 配置项 |
| `gateway/config.py` | 将配置桥接到 adapter 的 `extra` 字典 |
| `gateway/platforms/telegram.py` | 启动时设置 menu button、过滤命令、send() 中附带键盘 |

### config.py 添加配置项

```python
"telegram": {
    "menu_commands": "",      # 逗号分隔，控制菜单命令和顺序
    "reply_keyboard": "",     # 逗号分隔按钮文字，如 "🛑 /stop"
}
```

### gateway/config.py 桥接

```python
for _telegram_extra_key in ("guest_mode", "disable_link_previews",
    "observe_unmentioned_group_messages", "menu_commands", "reply_keyboard"):
```

### telegram.py 改动清单

1. **`__init__`** — 添加 `self._reply_keyboard_sent: set = set()`
2. **`connect()` / `_post_startup()`** — 添加 `set_chat_menu_button` + 命令过滤（两处）
3. **`send()`** — 添加 ReplyKeyboardMarkup 逻辑（第一个 chunk）
4. **`_ensure_forum_commands()`** — 同步命令过滤逻辑

## 验证方法

```bash
# 检查命令列表
curl -s "https://api.telegram.org/bot<TOKEN>/getMyCommands" | python3 -m json.tool

# 检查群聊命令
curl -s "https://api.telegram.org/bot<TOKEN>/getMyCommands" \
  -H "Content-Type: application/json" \
  -d '{"scope": {"type": "all_group_chats"}}'

# 手动发送键盘测试
curl -s "https://api.telegram.org/bot<TOKEN>/sendMessage" \
  -H "Content-Type: application/json" \
  -d '{
    "chat_id": <CHAT_ID>,
    "text": "test",
    "reply_markup": {
      "keyboard": [[{"text": "🛑 /stop"}]],
      "resize_keyboard": true,
      "one_time_keyboard": false
    }
  }'
```

## 常见坑

1. **`set_chat_menu_button` 没有 `scope` 参数** — python-telegram-bot 库用 `chat_id`，且仅支持私聊
2. **Forum 群键盘不跨 topic** — 必须每个 topic 单独发
3. **`ReplyKeyboardMarkup` 在 forum topic 内不显示** — 需要 per-topic 发送（`chat_id:thread_id` 作为 key）
4. **配置顺序即菜单顺序** — 过滤时保留配置中的顺序，不用 `_TELEGRAM_MENU_PRIORITY`
5. **Gateway 重启会重置命令列表** — 必须在启动代码中设置，不能只靠手动 API 调用
6. **`_reply_keyboard_sent` 重启清空** — 每次重启后首次回复会重新发送键盘（已存在的键盘不受影响）
