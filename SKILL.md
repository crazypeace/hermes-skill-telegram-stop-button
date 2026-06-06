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


ReplyKeyboardMarkup（底部常驻键盘）— 私聊 + 群组 + Forum

原理
```
from telegram import Bot, ReplyKeyboardMarkup, KeyboardButton

bot = Bot("TOKEN")

keyboard = ReplyKeyboardMarkup(
    [[KeyboardButton("/stop")]],
    resize_keyboard=True,      # 按钮自适应大小
    one_time_keyboard=False,   # 常驻不消失
    input_field_placeholder="输入消息或点击按钮...",  # 输入框占位文字（可选）
)

msg = await bot.send_message(
    chat_id=-1003918940882,
    message_thread_id=5511,    # topic ID，不传则发到 General
    text="键盘已就绪",
    reply_markup=keyboard,
)
```

多按钮版本：
```
keyboard = ReplyKeyboardMarkup(
    [
        [KeyboardButton("/stop")],
        [KeyboardButton("/status"), KeyboardButton("/new")],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
)
```



**关键点：**
- `_reply_keyboard_sent` 是 `set`，存储已发送键盘的 key
- 私聊/普通群：key = `chat_id`
- Forum 群：key = `chat_id:thread_id`（每个 topic 独立）


## 实现方案

在 用户 的当前对话 发送 底部常驻键盘, 要判断 清楚用户当前对话 是私聊, 还是group, 还是forum中的topic.

