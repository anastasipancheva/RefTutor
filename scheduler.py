import logging
import asyncio
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from database import Database
from notifications import notification_service

logger = logging.getLogger(__name__)


class BotScheduler:
    def __init__(self, bot):
        self.bot = bot
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """Запуск планировщика"""
        try:
            # Ежедневные напоминания в 9:00 по МСК
            self.scheduler.add_job(
                self.send_daily_reminders,
                CronTrigger(hour=9, minute=0, timezone='Europe/Moscow'),
                id='daily_reminders',
                name='Ежедневные напоминания'
            )

            self.scheduler.add_job(
                self.check_upcoming_lessons,
                IntervalTrigger(minutes=30),
                id='lesson_reminders',
                name='Напоминания об уроках'
            )

            # Проверка домашних заданий каждый час
            self.scheduler.add_job(
                self.check_homework_reminders,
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

    async def send_daily_reminders(self):
        """Отправка ежедневных напоминаний"""
        try:
            logger.info("🔔 Начинаем отправку ежедневных напоминаний")

            # Получаем всех пользователей
            users = await Database.get_all_users()

            for user in users:
                try:
                    user_id = user[0]
                    role = user[3]

                    if role == 'student':
                        await self._send_student_daily_reminder(user_id)
                    elif role == 'admin':
                        await self._send_tutor_daily_reminder(user_id)

                except Exception as user_error:
                    logger.error(f"❌ Ошибка отправки напоминания пользователю {user[0]}: {user_error}")
                    continue

            logger.info("✅ Ежедневные напоминания отправлены")

        except Exception as e:
            logger.error(f"❌ Ошибка в send_daily_reminders: {e}")

    async def _send_student_daily_reminder(self, student_id: int):
        """Отправка напоминания студенту"""
        try:
            # Получаем уроки на сегодня
            today = datetime.now().strftime('%Y-%m-%d')
            lessons = await Database.get_student_lessons_for_date(student_id, today)

            if lessons:
                reminder_text = f"🌅 <b>Доброе утро!</b>\n\n📅 У вас сегодня {len(lessons)} урок(ов):\n\n"

                for lesson in lessons:
                    lesson_time = lesson[4]  # время урока
                    tutor_name = lesson[7] if len(lesson) > 7 else "Репетитор"
                    reminder_text += f"• {lesson_time} - {tutor_name}\n"

                reminder_text += "\n💡 Не забудьте подготовиться к занятиям!"

                await self.bot.send_message(student_id, reminder_text)

        except Exception as e:
            logger.error(f"❌ Ошибка отправки напоминания студенту {student_id}: {e}")

    async def _send_tutor_daily_reminder(self, tutor_id: int):
        """Отправка напоминания репетитору"""
        try:
            # Получаем уроки на сегодня
            today = datetime.now().strftime('%Y-%m-%d')
            lessons = await Database.get_tutor_lessons_for_date(tutor_id, today)

            if lessons:
                reminder_text = f"🌅 <b>Доброе утро!</b>\n\n📅 У вас сегодня {len(lessons)} урок(ов):\n\n"

                for lesson in lessons:
                    lesson_time = lesson[4]  # время урока
                    student_name = lesson[7] if len(lesson) > 7 else "Ученик"
                    reminder_text += f"• {lesson_time} - {student_name}\n"

                reminder_text += "\n💡 Хорошего дня и продуктивных занятий!"

                await self.bot.send_message(tutor_id, reminder_text)

        except Exception as e:
            logger.error(f"❌ Ошибка отправки напоминания репетитору {tutor_id}: {e}")

    async def check_upcoming_lessons(self):
        """Проверка предстоящих уроков"""
        try:
            logger.info("🔍 Проверяем предстоящие уроки")

            # Получаем уроки на ближайший час
            current_time = datetime.now()
            one_hour_later = current_time + timedelta(hours=1)

            lessons = await Database.get_lessons_in_timeframe(
                current_time.strftime('%Y-%m-%d %H:%M'),
                one_hour_later.strftime('%Y-%m-%d %H:%M')
            )

            for lesson in lessons:
                try:
                    await self._send_lesson_reminder(lesson)
                except Exception as lesson_error:
                    logger.error(f"❌ Ошибка отправки напоминания об уроке: {lesson_error}")
                    continue

        except Exception as e:
            logger.error(f"❌ Ошибка в check_upcoming_lessons: {e}")

    async def _send_lesson_reminder(self, lesson):
        """Отправка напоминания об уроке"""
        try:
            lesson_id, student_id, tutor_id, lesson_date, lesson_time = lesson[:5]

            # Отправляем напоминание студенту
            student_text = f"⏰ <b>Напоминание об уроке!</b>\n\n📅 Урок начнется через час: {lesson_time}\n💡 Подготовьтесь к занятию!"
            await self.bot.send_message(student_id, student_text)

            # Отправляем напоминание репетитору
            tutor_text = f"⏰ <b>Напоминание об уроке!</b>\n\n📅 Урок начнется через час: {lesson_time}\n👤 Ученик готовится к занятию!"
            await self.bot.send_message(tutor_id, tutor_text)

        except Exception as e:
            logger.error(f"❌ Ошибка отправки напоминания об уроке: {e}")

    async def check_homework_reminders(self):
        """Проверка напоминаний о домашних заданиях"""
        try:
            logger.info("📚 Проверяем напоминания о ДЗ")

            # Получаем ДЗ с напоминаниями на текущее время
            current_datetime = datetime.now()
            homework_reminders = await Database.get_homework_reminders_due(current_datetime)

            for hw in homework_reminders:
                try:
                    await self._send_homework_reminder(hw)
                except Exception as hw_error:
                    logger.error(f"❌ Ошибка отправки напоминания о ДЗ: {hw_error}")
                    continue

        except Exception as e:
            logger.error(f"❌ Ошибка в check_homework_reminders: {e}")

    async def _send_homework_reminder(self, homework):
        """Отправка напоминания о домашнем задании"""
        try:
            hw_id, student_id, tutor_id, description = homework[:4]

            reminder_text = f"📚 <b>Напоминание о домашнем задании!</b>\n\n📝 {description}\n\n💡 Не забудьте выполнить задание!"
            await self.bot.send_message(student_id, reminder_text)

        except Exception as e:
            logger.error(f"❌ Ошибка отправки напоминания о ДЗ: {e}")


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
