import logging
from aiogram import Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import Database
from keyboards import get_message_type_keyboard, get_cancel_keyboard

logger = logging.getLogger(__name__)


class MessageStates(StatesGroup):
    waiting_for_message_content = State()
    waiting_for_message_type = State()


async def send_message_to_user(bot: Bot, sender_id: int, recipient_id: int, content: str, message_type: str = "text",
                               file_id: str = None):
    """Отправка сообщения между пользователями"""
    try:
        # Сохраняем в базу данных
        success = await Database.send_message(sender_id, recipient_id, content, message_type, file_id)

        if success:
            # Отправляем уведомление получателю
            sender_info = await Database.get_user(sender_id)
            sender_name = sender_info[2] if sender_info else f"Пользователь {sender_id}"

            notification_text = f"💬 Новое сообщение от {sender_name}:\n\n{content}"

            try:
                if message_type == "text":
                    await bot.send_message(recipient_id, notification_text)
                elif message_type == "photo" and file_id:
                    await bot.send_photo(recipient_id, file_id, caption=f"💬 Фото от {sender_name}")
                elif message_type == "voice" and file_id:
                    await bot.send_voice(recipient_id, file_id, caption=f"💬 Голосовое от {sender_name}")
                elif message_type == "document" and file_id:
                    await bot.send_document(recipient_id, file_id, caption=f"💬 Документ от {sender_name}")
                elif message_type == "video" and file_id:
                    await bot.send_video(recipient_id, file_id, caption=f"💬 Видео от {sender_name}")

            except Exception as e:
                logger.error(f"❌ Ошибка отправки уведомления получателю {recipient_id}: {e}")

        return success

    except Exception as e:
        logger.error(f"❌ Ошибка отправки сообщения: {e}")
        return False


async def handle_send_message(callback: CallbackQuery, state: FSMContext):
    """Обработчик начала отправки сообщения"""
    try:
        if not callback.data.startswith("send_message_"):
            return

        recipient_id = int(callback.data.split("_")[-1])

        # Получаем информацию о получателе
        recipient_info = await Database.get_user(recipient_id)
        if not recipient_info:
            await callback.answer("❌ Получатель не найден")
            return

        recipient_name = recipient_info[2] or f"Пользователь {recipient_id}"

        await callback.message.edit_text(
            f"💬 Отправка сообщения пользователю {recipient_name}\n\n"
            "Выберите тип сообщения:",
            reply_markup=get_message_type_keyboard(include_cancel=True)
        )

        # Сохраняем ID получателя
        await state.update_data(message_recipient_id=recipient_id)

    except Exception as e:
        logger.error(f"❌ Ошибка в handle_send_message: {e}")
        await callback.answer("❌ Произошла ошибка")


async def handle_message_type_selection(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора типа сообщения"""
    try:
        message_type = callback.data.replace("msg_", "")

        if message_type == "cancel":
            await callback.message.edit_text("❌ Отправка сообщения отменена")
            await state.clear()
            return

        await state.update_data(message_type=message_type)

        if message_type == "text":
            await callback.message.edit_text(
                "📝 Введите текст сообщения:",
                reply_markup=None
            )
            await state.set_state(MessageStates.waiting_for_message_content)
        else:
            type_names = {
                "photo": "фото",
                "voice": "голосовое сообщение",
                "file": "файл",
                "video": "видео"
            }
            await callback.message.edit_text(
                f"📎 Отправьте {type_names.get(message_type, message_type)}:",
                reply_markup=None
            )
            await state.set_state(MessageStates.waiting_for_message_content)

    except Exception as e:
        logger.error(f"❌ Ошибка в handle_message_type_selection: {e}")
        await callback.answer("❌ Произошла ошибка")


async def handle_message_content(message: Message, state: FSMContext, bot: Bot):
    """Обработчик содержимого сообщения"""
    try:
        data = await state.get_data()
        recipient_id = data.get("message_recipient_id")
        message_type = data.get("message_type", "text")

        if not recipient_id:
            await message.answer("❌ Ошибка: получатель не определен")
            await state.clear()
            return

        content = ""
        file_id = None

        if message_type == "text":
            content = message.text
        elif message_type == "photo" and message.photo:
            content = message.caption or "Фото"
            file_id = message.photo[-1].file_id
        elif message_type == "voice" and message.voice:
            content = "Голосовое сообщение"
            file_id = message.voice.file_id
        elif message_type == "document" and message.document:
            content = message.caption or message.document.file_name or "Документ"
            file_id = message.document.file_id
        elif message_type == "video" and message.video:
            content = message.caption or "Видео"
            file_id = message.video.file_id
        else:
            await message.answer("❌ Неподдерживаемый тип сообщения")
            return

        # Отправляем сообщение
        success = await send_message_to_user(
            bot,
            message.from_user.id,
            recipient_id,
            content,
            message_type,
            file_id
        )

        if success:
            await message.answer("✅ Сообщение отправлено!")
        else:
            await message.answer("❌ Ошибка отправки сообщения")

        await state.clear()

    except Exception as e:
        logger.error(f"❌ Ошибка в handle_message_content: {e}")
        await message.answer("❌ Произошла ошибка при отправке сообщения")
        await state.clear()
