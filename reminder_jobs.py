"""Выбор получателей и отправка напоминаний."""
import logging
from datetime import datetime
from html import escape

from reminder_queries import daily_lessons, upcoming_lessons, due_homework

from database import Database

logger = logging.getLogger(__name__)


class ReminderJobs:
    def __init__(self, bot):
        self.bot = bot

    async def send_daily_reminders(self):
        """Отправка ежедневных напоминаний"""
        try:
            logger.info("🔔 Начинаем отправку ежедневных напоминаний")

            # Получаем всех пользователей
            users = await Database.get_all_users()

            for user in users:
                try:
                    user_id = user[0]
                    if user[6]:
                        continue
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
            lessons = await daily_lessons(student_id, today, for_tutor=False)

            if lessons:
                reminder_text = f"🌅 <b>Доброе утро!</b>\n\n📅 У вас сегодня {len(lessons)} урок(ов):\n\n"

                for lesson_time, name in lessons:
                    reminder_text += f"• {lesson_time} - {escape(name)}\n"

                reminder_text += "\n💡 Не забудьте подготовиться к занятиям!"

                await self.bot.send_message(student_id, reminder_text)

        except Exception as e:
            logger.error(f"❌ Ошибка отправки напоминания студенту {student_id}: {e}")

    async def _send_tutor_daily_reminder(self, tutor_id: int):
        """Отправка напоминания репетитору"""
        try:
            # Получаем уроки на сегодня
            today = datetime.now().strftime('%Y-%m-%d')
            lessons = await daily_lessons(tutor_id, today, for_tutor=True)

            if lessons:
                reminder_text = f"🌅 <b>Доброе утро!</b>\n\n📅 У вас сегодня {len(lessons)} урок(ов):\n\n"

                for lesson_time, name in lessons:
                    reminder_text += f"• {lesson_time} - {escape(name)}\n"

                reminder_text += "\n💡 Хорошего дня и продуктивных занятий!"

                await self.bot.send_message(tutor_id, reminder_text)

        except Exception as e:
            logger.error(f"❌ Ошибка отправки напоминания репетитору {tutor_id}: {e}")

    async def check_upcoming_lessons(self):
        """Проверка предстоящих уроков"""
        try:
            logger.info("🔍 Проверяем предстоящие уроки")

            lessons = await upcoming_lessons(datetime.now())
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
            student_id, tutor_id, lesson_time, student_enabled, tutor_enabled = lesson
            text = f"⏰ <b>Напоминание об уроке!</b>\n\n📅 Начало в {lesson_time}"
            for recipient, enabled in ((student_id, student_enabled), (tutor_id, tutor_enabled)):
                if enabled:
                    try:
                        await self.bot.send_message(recipient, text)
                    except Exception:
                        logger.exception("Не удалось напомнить об уроке пользователю %s", recipient)
        except Exception as e:
            logger.error(f"❌ Ошибка отправки напоминания об уроке: {e}")

    async def check_homework_reminders(self):
        """Проверка напоминаний о домашних заданиях"""
        try:
            logger.info("📚 Проверяем напоминания о ДЗ")

            # Получаем ДЗ с напоминаниями на текущее время
            current_datetime = datetime.now()
            homework_reminders = await due_homework(current_datetime)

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
            student_id, description = homework

            reminder_text = f"📚 <b>Напоминание о домашнем задании!</b>\n\n📝 {escape(description)}\n\n💡 Не забудьте выполнить задание!"
            await self.bot.send_message(student_id, reminder_text)

        except Exception as e:
            logger.error(f"❌ Ошибка отправки напоминания о ДЗ: {e}")
