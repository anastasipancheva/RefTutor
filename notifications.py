import notification_views as views
from reply_actions import get_message_actions_keyboard
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database import Database

logger = logging.getLogger(__name__)


class MessageKind(Enum):
    TEXT = "text"
    VOICE = "voice"
    PHOTO = "photo"
    VIDEO = "video"
    FILE = "file"


@dataclass(frozen=True)
class OutgoingMessage:
    kind: MessageKind
    content: str
    file_id: Optional[str] = None

    def __post_init__(self):
        if not isinstance(self.kind, MessageKind):
            raise ValueError("Неизвестный тип сообщения")
        if self.kind is not MessageKind.TEXT and not (self.file_id or "").strip():
            raise ValueError("Для вложения нужен file_id")

    async def send(self, bot: Bot, recipient_id: int):
        if self.kind is MessageKind.TEXT:
            await bot.send_message(recipient_id, self.content, parse_mode="HTML")
            return
        send_media = {
            MessageKind.VOICE: bot.send_voice,
            MessageKind.PHOTO: bot.send_photo,
            MessageKind.VIDEO: bot.send_video,
            MessageKind.FILE: bot.send_document,
        }
        await send_media[self.kind](recipient_id, self.file_id, caption=self.content)


class NotificationService:
    def __init__(self, bot: Bot):
        self.bot = bot

    async def notify_lesson_added(self, student_id: int, lesson_datetime: str, tutor_name: str):
        """Уведомление о добавлении урока"""
        try:
            message, reply_markup = views.lesson_added(tutor_name, lesson_datetime)

            return await send_notification_to_user(self.bot, student_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления о новом уроке: {e}")
            return False

    async def notify_lesson_cancelled(self, student_id: int, lesson_datetime: str, tutor_name: str):
        """Уведомление об отмене урока"""
        try:
            message, reply_markup = views.lesson_cancelled(tutor_name, lesson_datetime)

            return await send_notification_to_user(self.bot, student_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления об отмене урока: {e}")
            return False

    async def notify_lesson_rescheduled(self, student_id: int, old_datetime: str, new_datetime: str, tutor_name: str):
        """Уведомление о переносе урока"""
        try:
            message, reply_markup = views.lesson_rescheduled(tutor_name, old_datetime, new_datetime)

            return await send_notification_to_user(self.bot, student_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления о переносе урока: {e}")
            return False

    async def notify_tutor_of_student_request(self, bot: Bot, tutor_id: int, student_id: int):
        """Уведомление репетитора о новой заявке ученика"""
        try:
            student = await Database.get_user(student_id)
            student_name = student[2] if student else f"Ученик {student_id}"

            message, reply_markup = views.tutor_of_student_request(student_name, student_id)

            return await send_notification_to_user(bot, tutor_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления о заявке: {e}")
            return False

    async def send_direct_message(self, sender_id: int, recipient_id: int, content: str,
                                  message_type: str = "text", file_id: str = None):
        """Отправка прямого сообщения между пользователями"""
        try:
            # Получаем информацию об отправителе
            sender = await Database.get_user(sender_id)
            if not sender:
                logger.error(f"Отправитель с ID {sender_id} не найден")
                return False

            sender_name = sender[2] or sender[1] or f"Пользователь {sender_id}"

            # Формируем сообщение с указанием отправителя
            message_text = f"💬 <b>Сообщение от {sender_name}:</b>\n\n{content}"

            # Отправляем сообщение получателю
            success = await send_message_to_user(self.bot, recipient_id, message_text, message_type, file_id, sender_id)

            if success:
                # Сохраняем сообщение в базу данных
                await Database.send_message(sender_id, recipient_id, content, message_type, file_id)
                logger.info(f"✅ Прямое сообщение отправлено от {sender_id} к {recipient_id}")
                return True

            return False

        except Exception as e:
            logger.error(f"❌ Ошибка отправки прямого сообщения: {e}")
            return False

    async def send_homework_notification(self, student_id: int, homework_text: str, tutor_name: str):
        """Отправка уведомления о домашнем задании"""
        try:
            message, reply_markup = views.homework_assigned(tutor_name, homework_text)

            success = await send_notification_to_user(self.bot, student_id, message, reply_markup)

            if success:
                logger.info(f"✅ Уведомление о ДЗ отправлено ученику {student_id}")

            return success

        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления о ДЗ: {e}")
            return False

    async def notify_request_approved(self, bot: Bot, student_id: int, tutor_name: str):
        """Уведомление о принятии заявки"""
        try:
            message, reply_markup = views.request_approved(tutor_name)

            return await send_notification_to_user(bot, student_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления о принятии заявки: {e}")
            return False

    async def notify_request_rejected(self, student_id: int, tutor_name: str):
        """Уведомление об отклонении заявки"""
        try:
            message, reply_markup = views.request_rejected(tutor_name)

            return await send_notification_to_user(self.bot, student_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления об отклонении заявки: {e}")
            return False

    async def notify_homework_assigned(self, student_id: int, homework_preview: str, tutor_name: str):
        """Уведомление о назначении ДЗ"""
        try:
            message, reply_markup = views.homework_assigned(tutor_name, homework_preview)

            return await send_notification_to_user(self.bot, student_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления о ДЗ: {e}")
            return False

    async def notify_message_received(self, recipient_id: int, sender_name: str, message_preview: str):
        """Уведомление о получении сообщения"""
        try:
            message, reply_markup = views.message_received(sender_name, message_preview)

            return await send_notification_to_user(self.bot, recipient_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления о сообщении: {e}")
            return False

    async def notify_group_lesson_created(self, student_id: int, group_name: str, lesson_datetime: str,
                                          tutor_name: str):
        """Уведомление о создании группового урока"""
        try:
            message, reply_markup = views.group_lesson_created(tutor_name, group_name, lesson_datetime)

            return await send_notification_to_user(self.bot, student_id, message, reply_markup)
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления о групповом уроке: {e}")
            return False


notification_service = None


def init_notification_service(bot: Bot):
    """Инициализация сервиса уведомлений"""
    global notification_service
    notification_service = NotificationService(bot)
    return notification_service


async def send_notification_to_user(bot: Bot, user_id: int, text: str, reply_markup: InlineKeyboardMarkup = None):
    """Отправка уведомления пользователю"""
    try:
        await bot.send_message(user_id, text, reply_markup=reply_markup, parse_mode="HTML")
        logger.info(f"✅ Уведомление отправлено пользователю {user_id}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка отправки уведомления пользователю {user_id}: {e}")
        return False


async def send_message_to_user(bot: Bot, recipient_id: int, content: str, message_type: str = "text",
                               file_id: str = None, sender_id: int = None):
    """Отправка сообщения пользователю"""
    try:
        message = OutgoingMessage(MessageKind(message_type), content, file_id)
        await message.send(bot, recipient_id)

        # Добавляем кнопку ответа если есть отправитель
        if sender_id:
            reply_markup = get_message_actions_keyboard(sender_id)
            await bot.send_message(recipient_id, "👆 Сообщение от вашего репетитора", reply_markup=reply_markup)

        logger.info(f"✅ Сообщение отправлено пользователю {recipient_id}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка отправки сообщения пользователю {recipient_id}: {e}")
        return False
