"""Telegram bot entry point."""
import logging
import sys
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from config import settings
import models.database as db_module
from models.database import Base, init_db
from services.reservation_service import ReservationService
from agents.reservation_agent import AgentSessionManager

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def build_session_manager() -> AgentSessionManager:
    init_db(settings.database_url)
    db = db_module._SessionLocal()
    service = ReservationService(db)

    from langchain_openai import ChatOpenAI
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.openai_api_key,
    )
    return AgentSessionManager(service, llm)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "¡Hola! Soy el asistente de reservas de autos. "
        "Puedo ayudarte a verificar disponibilidad y hacer reservas. ¿En qué te puedo ayudar?"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    session_manager: AgentSessionManager = context.bot_data["session_manager"]
    user_id = str(update.effective_user.id)
    text = update.message.text

    await update.message.chat.send_action("typing")

    try:
        response = session_manager.process_message(user_id, text)
    except Exception as e:
        logger.error("Error procesando mensaje de user %s: %s", user_id, e)
        response = "Ocurrió un error. Por favor intentá de nuevo."

    await update.message.reply_text(response)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Error en el bot: %s", context.error)


def main() -> None:
    if not settings.telegram_token:
        print("Error: falta TELEGRAM_TOKEN en el .env", file=sys.stderr)
        sys.exit(1)
    if not settings.openai_api_key:
        print("Error: falta OPENAI_API_KEY en el .env", file=sys.stderr)
        sys.exit(1)

    session_manager = build_session_manager()

    app = Application.builder().token(settings.telegram_token).build()
    app.bot_data["session_manager"] = session_manager

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)

    logger.info("Bot iniciado. Esperando mensajes...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
