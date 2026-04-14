import os
import re
import json
import time
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from dataclasses import dataclass, field

import httpx
import websockets
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.error import TelegramError

# ───────── КОНФИГУРАЦИЯ ─────────
NEOCORTEX_API_URL = os.getenv("NEOCORTEX_API_URL", "http://localhost:8000")
NEOCORTEX_API_KEY = os.getenv("NEOCORTEX_API_KEY", "")
NEOCORTEX_WS_URL = NEOCORTEX_API_URL.replace("http", "ws").replace("https", "wss") + "/ws"
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY", "")
LANGSMITH_PROJECT = os.getenv("LANGSMITH_PROJECT", "neocortex-tg-adapter")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ───────── МЕНЕДЖЕР СЕССИЙ ─────────
@dataclass
class UserSession:
    mode: str = "default"
    last_session_id: Optional[str] = None
    history: list = field(default_factory=list)
    updated_at: float = field(default_factory=time.monotonic)

session_store: Dict[str, UserSession] = {}

# ───────── LANGSMITH ИНСТРУМЕНТАЦИЯ ─────────
ls_client = None
if LANGSMITH_API_KEY:
    try:
        from langsmith import Client
        ls_client = Client(api_key=LANGSMITH_API_KEY, project_name=LANGSMITH_PROJECT)
        logger.info("✅ LangSmith клиент инициализирован")
    except Exception as e:
        logger.warning(f"⚠️ LangSmith инициализация провалена: {e}")

# ───────── УТИЛИТЫ ─────────
def escape_md_v2(text: str) -> str:
    """Безопасное экранирование для Telegram MarkdownV2"""
    return re.sub(r'([_*\[\]()~`>#+\-=|{}.!])', r'\\\1', text)

async def safe_edit(msg, text: str, chat_id: str, throttle: Dict[str, float]):
    """Редактирование с троттлингом 2.5s (лимит Telegram: ~20 edits/min)"""
    now = time.monotonic()
    if now - throttle.get(chat_id, 0) < 2.5:
        return
    try:
        safe = escape_md_v2(text[:4090])
        await msg.edit_text(safe + "\n\n" if len(text) > 4090 else safe, parse_mode="MarkdownV2")
        throttle[chat_id] = time.monotonic()
    except TelegramError as e:
        logger.debug(f"Edit skipped: {e}")

# ───────── ОСНОВНОЙ АДАПТЕР ─────────
class NeocortexTGAdapter:
    def __init__(self):
        self.edit_throttle: Dict[str, float] = {}

    async def _log_ls(self, run_id: Optional[str], chat_id: str, inputs: dict, outputs: dict, latency: float):
        """Асинхронное логирование в LangSmith"""
        if not ls_client or not run_id:
            return
        try:
            ls_client.update_run(
                run_id,
                outputs=outputs,
                end_time=datetime.utcnow(),
                metadata={
                    "telegram_chat_id": chat_id,
                    "mode": inputs.get("mode", "default"),
                    "snapshot_id": outputs.get("snapshot_id"),
                    "latency_sec": round(latency, 2),
                    "status": outputs.get("status", "success")
                }
            )
        except Exception as e:
            logger.debug(f"LangSmith update skipped: {e}")

    async def process_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, force_session_id: Optional[str] = None):
        chat_id = str(update.effective_chat.id)
        user_id = update.effective_user.id
        sess = session_store.setdefault(chat_id, UserSession())
        
        # Режимы влияют на системный промпт через context
        mode_context = {"mode": sess.mode, "history": sess.history[-3:]}
        session_id = force_session_id or f"{chat_id}_{user_id}_{int(time.time())}"
        
        # LangSmith run start
        ls_run_id = None
        start_ts = time.monotonic()
        if ls_client:
            try:
                run = ls_client.create_run(
                    name="tg_interaction",
                    inputs={"text": text, "mode": sess.mode, "chat_id": chat_id},
                    run_type="chain",
                    project_name=LANGSMITH_PROJECT
                )
                ls_run_id = run.id
            except Exception: pass

        # Индикатор
        msg = await update.message.reply_text("⏳ `Интегратор обрабатывает...`", quote=True, parse_mode="MarkdownV2")
        
        try:
            # WS Stream
            ws_ok = False
            buffer = ""
            async with websockets.connect(f"{NEOCORTEX_WS_URL}/{session_id}") as ws:
                await ws.send(json.dumps({"text": text, "context": mode_context}))
                async for raw in ws:
                    data = json.loads(raw)
                    if data["type"] == "chunk":
                        buffer += data["token"]
                        if len(buffer) % 60 == 0:
                            await safe_edit(msg, buffer, chat_id, self.edit_throttle)
                    elif data["type"] == "done":
                        buffer += f"\n\n📦 `Снапшот: {data['snapshot_id']}`"
                        await safe_edit(msg, buffer, chat_id, self.edit_throttle)
                        sess.last_session_id = session_id
                        sess.updated_at = time.monotonic()
                        ws_ok = True
                        break
                    elif data["type"] == "error":
                        await msg.edit_text(f"⚠️ `Ядро: {escape_md_v2(data['message'])}`", parse_mode="MarkdownV2")
                        await self._log_ls(ls_run_id, chat_id, {"text": text, "mode": sess.mode}, {"status": "error_ws", "message": data["message"]}, time.monot()-start_ts)
                        return

            # HTTP Fallback
            if not ws_ok:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(
                        f"{NEOCORTEX_API_URL}/session",
                        json={"text": text, "session_id": session_id, "context": mode_context},
                        headers={"X-API-Key": NEOCORTEX_API_KEY}
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    reply = data["response_text"]
                    if data.get("snapshot_id"):
                        reply += f"\n\n📦 `Снапшот: {data['snapshot_id']}`"
                    await msg.edit_text(escape_md_v2(reply), parse_mode="MarkdownV2")
                    sess.last_session_id = session_id

            # LangSmith finish
            await self._log_ls(ls_run_id, chat_id, {"text": text, "mode": sess.mode}, {"status": "success", "snapshot_id": sess.last_session_id}, time.monot()-start_ts)

        except Exception as e:
            logger.error(f"Unhandled error: {e}")
            await msg.edit_text("⚠️ `Внутренняя ошибка адаптера. Попробуйте позже.`", parse_mode="MarkdownV2")
            await self._log_ls(ls_run_id, chat_id, {"text": text, "mode": sess.mode}, {"status": "exception", "error": str(e)}, time.monot()-start_ts)

    # ───────── ХЕНДЛЕРЫ ─────────
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "🧠 `Внешний Неокортекс v12.0 активен.`\n\n"
            "Команды:\n"
            "`/mode` — выбрать режим анализа\n"
            "`/continue <текст>` — продолжить сессию\n"
            "`/status` — проверить связь с ядром\n"
            "`/clear` — сбросить контекст",
            parse_mode="MarkdownV2"
        )

    async def cmd_mode(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        keyboard = [
            [InlineKeyboardButton("🔍 Diagnostic", callback_data="mode_diagnostic"),
             InlineKeyboardButton("🧘 Somatic", callback_data="mode_somatic")],
            [InlineKeyboardButton("👥 Shadow", callback_data="mode_shadow"),
             InlineKeyboardButton("⚖️ Default", callback_data="mode_default")]
        ]
        await update.message.reply_text("Выберите режим анализа:", reply_markup=InlineKeyboardMarkup(keyboard))

    async def mode_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        mode = query.data.split("_")[1]
        chat_id = str(query.message.chat_id)
        session_store.setdefault(chat_id, UserSession()).mode = mode
        await query.edit_message_text(f"✅ Режим: `{mode.upper()}`\nОтправьте текст для анализа.", parse_mode="MarkdownV2")

    async def cmd_continue(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = str(update.effective_chat.id)
        sess = session_store.get(chat_id)
        if not sess or not sess.last_session_id:
            await update.message.reply_text("⚠️ Нет активной сессии. Начните диалог командой `/mode` или отправьте текст.")
            return
        text = " ".join(context.args).strip()
        if not text:
            await update.message.reply_text("⚠️ Укажите текст: `/continue ваш запрос`", parse_mode="MarkdownV2")
            return
        await self.process_message(update, context, text, force_session_id=sess.last_session_id)

    async def cmd_clear(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = str(update.effective_chat.id)
        session_store.pop(chat_id, None)
        await update.message.reply_text("🧹 `Контекст сброшен. Новая сессия.`", parse_mode="MarkdownV2")

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{NEOCORTEX_API_URL}/health")
                data = resp.json()
                await update.message.reply_text(f"✅ `Ядро: {data['status']}`\n📦 `Версия: {data['version']}`", parse_mode="MarkdownV2")
        except Exception as e:
            await update.message.reply_text(f"⚠️ `Ядро недоступно: {e}`", parse_mode="MarkdownV2")

def run():
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("Установите TELEGRAM_BOT_TOKEN в .env")
        
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    adapter = NeocortexTGAdapter()
    
    app.add_handler(CommandHandler("start", adapter.cmd_start))
    app.add_handler(CommandHandler("mode", adapter.cmd_mode))
    app.add_handler(CallbackQueryHandler(adapter.mode_callback, pattern="^mode_"))
    app.add_handler(CommandHandler("continue", adapter.cmd_continue))
    app.add_handler(CommandHandler("clear", adapter.cmd_clear))
    app.add_handler(CommandHandler("status", adapter.cmd_status))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, lambda u, c: adapter.process_message(u, c, u.message.text.strip())))
    
    logger.info("🤖 Запуск Telegram-адаптера с LangSmith Tracing и режимной маршрутизацией...")
    app.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    run()