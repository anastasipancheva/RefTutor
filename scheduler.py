import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from reminder_jobs import ReminderJobs

logger = logging.getLogger(__name__)


class BotScheduler:
    def __init__(self, bot):
        self.jobs = ReminderJobs(bot)
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """Запуск планировщика"""
        try:
            # Ежедневные напоминания в 9:00 по МСК
            self.scheduler.add_job(
                self.jobs.send_daily_reminders,
                CronTrigger(hour=9, minute=0, timezone='Europe/Moscow'),
                id='daily_reminders',
                name='Ежедневные напоминания'
            )

            self.scheduler.add_job(
                self.jobs.check_upcoming_lessons,
                IntervalTrigger(minutes=30),
                id='lesson_reminders',
                name='Напоминания об уроках'
            )

            # Проверка домашних заданий каждый час
            self.scheduler.add_job(
                self.jobs.check_homework_reminders,
                IntervalTrigger(hours=1),
                id='homework_reminders',
                name='Напоминания о ДЗ'
            )

            self.scheduler.start()
            logger.info("✅ Планировщик запущен успешно")

        except Exception as e:
            logger.error(f"❌ Ошибка запуска планировщика: {e}")

    def stop(self):
        """Остановка планировщика"""
        try:
            self.scheduler.shutdown()
            logger.info("✅ Планировщик остановлен")
        except Exception as e:
            logger.error(f"❌ Ошибка остановки планировщика: {e}")

# Глобальный экземпляр планировщика
scheduler_instance = None


def init_scheduler(bot):
    """Инициализация планировщика"""
    global scheduler_instance
    scheduler_instance = BotScheduler(bot)
    return scheduler_instance


def start_scheduler(bot=None):
    """Запуск планировщика"""
    global scheduler_instance

    # Если передан bot и планировщик не инициализирован, инициализируем его
    if bot and not scheduler_instance:
        scheduler_instance = BotScheduler(bot)

    # Запускаем планировщик если он существует
    if scheduler_instance:
        scheduler_instance.start()
    else:
        logger.error("❌ Планировщик не инициализирован. Используйте init_scheduler(bot) сначала.")


def stop_scheduler():
    """Остановка планировщика"""
    if scheduler_instance:
        scheduler_instance.stop()
