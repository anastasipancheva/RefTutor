import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from database import Database
from handlers import common, admin, student, superadmin
from notifications import init_notification_service
from constants import BOT_TOKEN
from scheduler import start_scheduler, stop_scheduler

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('bot.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


async def main():
    """Основная функция запуска бота"""
    try:
        if not BOT_TOKEN:
            raise RuntimeError("Укажите BOT_TOKEN в .env или переменных окружения")
        # Инициализация базы данных
        await Database.init_db()
        logger.info("✅ База данных инициализирована")

        bot = Bot(
            token=BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )

        # Создание диспетчера с хранилищем состояний
        dp = Dispatcher(storage=MemoryStorage())

        dp.include_router(superadmin.router)  # Суперадмин первым
        dp.include_router(admin.router)  # Админ вторым
        dp.include_router(student.router)  # Студент третьим
        dp.include_router(common.router)  # Общие команды в конце

        # Регистрируем callback обработчики для всех кнопок
        # from handlers.common import handle_callback_query
        # from handlers.admin import handle_admin_callback
        # from handlers.student import handle_student_callback
        # from handlers.superadmin import handle_superadmin_callback
        #
        # dp.callback_query.register(handle_superadmin_callback)
        # dp.callback_query.register(handle_admin_callback)
        # dp.callback_query.register(handle_student_callback)
        # dp.callback_query.register(handle_callback_query)

        init_notification_service(bot)
        logger.info("✅ Сервис уведомлений инициализирован")

        # Start scheduler for automatic notifications
        start_scheduler(bot)
        logger.info("✅ Планировщик уведомлений запущен")

        # Запуск бота
        logger.info("🚀 Бот запускается...")
        await dp.start_polling(bot)

    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        sys.exit(1)
    finally:
        stop_scheduler()
        # Закрытие соединения с базой данных
        await Database.close()
        logger.info("🛑 Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Получен сигнал остановки")
    except Exception as e:
        logger.error(f"❌ Неожиданная ошибка: {e}")
