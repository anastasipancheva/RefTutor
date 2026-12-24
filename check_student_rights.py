import student_menu
from homework_content import HomeworkContent
import logging
from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from database import Database
from keyboards import (
    get_main_menu_keyboard, get_student_homework_list_keyboard,
    get_student_homework_actions_keyboard, get_student_homework_content_keyboard,
    get_student_lessons_keyboard, get_lesson_actions_keyboard,
    get_confirmation_keyboard, get_cancel_button, get_contact_tutor_keyboard,
    get_message_type_keyboard
)
from states import (
    StudentStates, StudentHomeworkStates, StudentQuestionStates,
    MessageStates
)
from constants import ROLES, CONTENT_TYPES
from notifications import notification_service

logger = logging.getLogger(__name__)
router = Router()


# Проверка прав ученика
async def check_student_rights(user_id: int) -> bool:
    """Проверка прав ученика"""
    user = await Database.get_user(user_id)
    return user and user[3] in [ROLES["STUDENT"], ROLES["UNREGISTERED"]]


# Мои уроки
@router.message(F.text == student_menu.LESSONS)
async def my_lessons(message: Message, state: FSMContext):
    """Просмотр уроков ученика"""
    try:
        if not await check_student_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав ученика.")
            return

        await state.clear()

        # Получаем предстоящие уроки
        lessons = await Database.get_student_upcoming_lessons(message.from_user.id)

        if not lessons:
            await message.answer(
                "📅 <b>У вас пока нет запланированных уроков.</b>\n\n"
                "Когда репетитор назначит уроки, они появятся здесь.",
                reply_markup=get_main_menu_keyboard(ROLES["STUDENT"])
            )
            return

        lessons_text = f"📅 <b>Ваши предстоящие уроки ({len(lessons)})</b>\n\n"

        for lesson in lessons:
            # ИСПРАВЛЕНО: Правильное распаковывание данных урока
            lesson_id, student_id, tutor_id, lesson_date, lesson_time, duration, status, cost = lesson

            # Получаем информацию о репетиторе
            tutor_info = await Database.get_tutor(tutor_id)
            tutor_name = tutor_info[1] if tutor_info else f"Репетитор {tutor_id}"

            try:
                date_obj = datetime.strptime(lesson_date, "%Y-%m-%d")
                formatted_date = date_obj.strftime("%d.%m.%Y")
                day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date_obj.weekday()]
                lessons_text += f"📚 <b>{tutor_name}</b>\n"
                lessons_text += f"📅 {formatted_date} ({day_name}) в {lesson_time}\n"
                lessons_text += f"💰 Стоимость: {cost} руб.\n\n"
            except:
                lessons_text += f"📚 <b>{tutor_name}</b>\n"
                lessons_text += f"📅 {lesson_date} в {lesson_time}\n"
                lessons_text += f"💰 Стоимость: {cost} руб.\n\n"

        await message.answer(
            lessons_text,
            reply_markup=await get_student_lessons_keyboard(lessons)
        )

    except Exception as e:
        logger.error(f"❌ Ошибка в my_lessons: {e}")
        await message.answer("❌ Произошла ошибка при получении уроков.")


@router.callback_query(F.data.startswith("lesson_"))
async def view_lesson_details(callback: CallbackQuery, state: FSMContext):
    """Просмотр деталей урока"""
    try:
        lesson_id = int(callback.data.split("_")[1])

        lesson = await Database.get_lesson_by_id(lesson_id)
        if not lesson:
            await callback.message.edit_text("❌ Урок не найден.")
            await callback.answer()
            return

        # Получаем информацию о репетиторе
        tutor_info = await Database.get_tutor(lesson[2])  # tutor_id
        tutor_name = tutor_info[1] if tutor_info else f"Репетитор {lesson[2]}"

        try:
            date_obj = datetime.strptime(lesson[3], "%Y-%m-%d")  # lesson_date
            formatted_date = date_obj.strftime("%d.%m.%Y")
            day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date_obj.weekday()]
        except:
            formatted_date = lesson[3]
            day_name = ""

        lesson_text = f"""📚 <b>Детали урока</b>

👨‍🏫 <b>Репетитор:</b> {tutor_name}
📅 <b>Дата:</b> {formatted_date} {f'({day_name})' if day_name else ''}
🕐 <b>Время:</b> {lesson[4]}
⏱️ <b>Длительность:</b> {lesson[5]} мин
💰 <b>Стоимость:</b> {lesson[7]} руб
📊 <b>Статус:</b> {lesson[6]}"""

        # Проверяем, можно ли отменить урок (за 24 часа)
        can_cancel = await Database.can_cancel_lesson(lesson_id)

        # Создаем клавиатуру с действиями
        builder = InlineKeyboardBuilder()
        if can_cancel:
            builder.add(InlineKeyboardButton(
                text="❌ Отменить урок",
                callback_data=f"cancel_student_lesson_{lesson_id}"
            ))
        builder.add(InlineKeyboardButton(
            text="🔄 Перенести урок",
            callback_data=f"reschedule_student_lesson_{lesson_id}"
        ))
        builder.add(InlineKeyboardButton(
            text="🔙 Назад к урокам",
            callback_data="back_to_lessons"
        ))
        builder.adjust(1)

        await callback.message.edit_text(lesson_text, reply_markup=builder.as_markup())
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в view_lesson_details: {e}")
        await callback.message.edit_text("❌ Произошла ошибка при просмотре урока.")
        await callback.answer()


@router.callback_query(F.data.startswith("cancel_student_lesson_"))
async def cancel_student_lesson(callback: CallbackQuery, state: FSMContext):
    """Отмена урока учеником"""
    try:
        lesson_id = int(callback.data.split("_")[3])

        # Проверяем, можно ли отменить урок
        can_cancel = await Database.can_cancel_lesson(lesson_id)
        if not can_cancel:
            await callback.message.edit_text(
                "❌ <b>Урок нельзя отменить</b>\n\n"
                "Урок можно отменить не позднее чем за 24 часа до начала."
            )
            await callback.answer()
            return

        # Получаем информацию об уроке
        lesson = await Database.get_lesson_by_id(lesson_id)
        if not lesson:
            await callback.message.edit_text("❌ Урок не найден.")
            await callback.answer()
            return

        try:
            date_obj = datetime.strptime(lesson[3], "%Y-%m-%d")
            formatted_date = date_obj.strftime("%d.%m.%Y")
        except:
            formatted_date = lesson[3]

        await callback.message.edit_text(
            f"❌ <b>Отмена урока</b>\n\n"
            f"📅 <b>Дата:</b> {formatted_date}\n"
            f"🕐 <b>Время:</b> {lesson[4]}\n\n"
            f"❓ <b>Вы уверены, что хотите отменить этот урок?</b>",
            reply_markup=get_confirmation_keyboard("cancel_lesson_confirm", lesson_id)
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в cancel_student_lesson: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(F.data.startswith("cancel_lesson_confirm_yes_"))
async def confirm_cancel_lesson(callback: CallbackQuery, state: FSMContext):
    """Подтверждение отмены урока"""
    try:
        lesson_id = int(callback.data.split("_")[4])

        # Получаем информацию об уроке
        lesson = await Database.get_lesson_by_id(lesson_id)
        if not lesson:
            await callback.message.edit_text("❌ Урок не найден.")
            await callback.answer()
            return

        # Отменяем урок
        success = await Database.cancel_lesson(lesson_id)

        if success:
            # Уведомляем репетитора
            tutor_id = lesson[2]
            lesson_datetime = f"{lesson[3]} {lesson[4]}"
            await notification_service.notify_lesson_cancelled(
                tutor_id,
                lesson_datetime,
                callback.from_user.full_name or "Ученик"
            )

            await callback.message.edit_text(
                "✅ <b>Урок отменен!</b>\n\n"
                "📨 Репетитор получил уведомление об отмене."
            )
        else:
            await callback.message.edit_text("❌ Произошла ошибка при отмене урока.")

        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в confirm_cancel_lesson: {e}")
        await callback.message.edit_text("❌ Произошла ошибка при отмене урока.")
        await callback.answer()


# Мои ДЗ
@router.message(F.text == student_menu.HOMEWORK)
async def my_homework(message: Message, state: FSMContext):
    """Просмотр домашних заданий ученика"""
    try:
        if not await check_student_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав ученика.")
            return

        await state.clear()

        # Получаем домашние задания
        homework_list = await Database.get_homework_for_student(message.from_user.id)

        if not homework_list:
            await message.answer(
                "📚 <b>У вас пока нет домашних заданий.</b>\n\n"
                "Когда репетитор назначит задания, они появятся здесь.",
                reply_markup=get_main_menu_keyboard(ROLES["STUDENT"])
            )
            return

        homework_text = f"📚 <b>Ваши домашние задания ({len(homework_list)})</b>\n\n"

        for hw in homework_list:
            hw_id, tutor_id, student_id, content_type, content_data, description, assigned_at, reminder_date, reminder_time, is_completed = hw

            # Получаем информацию о репетиторе
            tutor_info = await Database.get_tutor(tutor_id)
            tutor_name = tutor_info[1] if tutor_info else f"Репетитор {tutor_id}"

            try:
                date_obj = datetime.fromisoformat(assigned_at.replace(' ', 'T'))
                formatted_date = date_obj.strftime("%d.%m.%Y")
            except:
                formatted_date = assigned_at.split(' ')[0] if ' ' in assigned_at else assigned_at

            status = "✅ Выполнено" if is_completed else "⏳ В работе"
            preview = content_data[:50] + "..." if len(content_data) > 50 else content_data

            homework_text += f"👨‍🏫 <b>{tutor_name}</b> ({status})\n"
            homework_text += f"📅 {formatted_date}\n"
            homework_text += f"📝 {preview}\n\n"

        await message.answer(
            homework_text,
            reply_markup=await get_student_homework_list_keyboard(homework_list)
        )

    except Exception as e:
        logger.error(f"❌ Ошибка в my_homework: {e}")
        await message.answer("❌ Произошла ошибка при получении домашних заданий.")


@router.callback_query(F.data.startswith("view_homework_"))
async def view_homework_details(callback: CallbackQuery, state: FSMContext):
    """Просмотр деталей домашнего задания"""
    try:
        homework_id = int(callback.data.split("_")[2])

        homework = await Database.get_homework_by_id(homework_id)
        if not homework:
            await callback.message.edit_text("❌ Домашнее задание не найдено.")
            await callback.answer()
            return

        # Получаем информацию о репетиторе
        tutor_info = await Database.get_tutor(homework[1])  # tutor_id
        tutor_name = tutor_info[1] if tutor_info else f"Репетитор {homework[1]}"

        try:
            date_obj = datetime.fromisoformat(homework[6].replace(' ', 'T'))  # assigned_at
            formatted_date = date_obj.strftime("%d.%m.%Y %H:%M")
        except:
            formatted_date = homework[6]

        homework_text = f"""📚 <b>Домашнее задание</b>

👨‍🏫 <b>От репетитора:</b> {tutor_name}
📅 <b>Назначено:</b> {formatted_date}
📝 <b>Тип:</b> {homework[3]}

📄 <b>Задание:</b>
{homework[4]}"""

        if homework[5]:  # description
            homework_text += f"\n\n💭 <b>Дополнительно:</b>\n{homework[5]}"

        if homework[7] and homework[8]:  # reminder_date and reminder_time
            try:
                reminder_date_obj = datetime.strptime(homework[7], "%Y-%m-%d")
                reminder_formatted = reminder_date_obj.strftime("%d.%m.%Y")
                homework_text += f"\n\n🔔 <b>Напоминание:</b> {reminder_formatted} в {homework[8]}"
            except:
                homework_text += f"\n\n🔔 <b>Напоминание:</b> {homework[7]} в {homework[8]}"

        await callback.message.edit_text(
            homework_text,
            reply_markup=get_student_homework_actions_keyboard(homework_id)
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в view_homework_details: {e}")
        await callback.message.edit_text("❌ Произошла ошибка при просмотре задания.")
        await callback.answer()


@router.callback_query(F.data.startswith("submit_homework_"))
async def submit_homework_start(callback: CallbackQuery, state: FSMContext):
    """Начало отправки домашнего задания"""
    try:
        homework_id = int(callback.data.split("_")[2])
        await state.update_data(homework_id=homework_id)

        await callback.message.edit_text(
            "📤 <b>Отправка домашнего задания</b>\n\n"
            "📝 Выберите тип ответа:",
            reply_markup=get_student_homework_content_keyboard()
        )
        await state.set_state(StudentHomeworkStates.waiting_for_submission_type)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в submit_homework_start: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(StudentHomeworkStates.waiting_for_submission_type, F.data.startswith("student_hw_"))
async def select_submission_type(callback: CallbackQuery, state: FSMContext):
    """Выбор типа отправки ДЗ"""
    try:
        submission_type = callback.data.split("_")[2]
        await state.update_data(submission_type=submission_type)

        type_names = {
            "text": "текстовый ответ",
            "voice": "голосовое сообщение",
            "photo": "фото",
            "file": "файл",
            "video": "видео"
        }

        await callback.message.edit_text(
            f"📝 <b>Отправьте {type_names.get(submission_type, 'ответ')}</b>\n\n"
            f"💡 Просто отправьте сообщение с вашим ответом."
        )
        await state.set_state(StudentHomeworkStates.waiting_for_submission_content)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в select_submission_type: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.message(StudentHomeworkStates.waiting_for_submission_content)
async def process_homework_submission(message: Message, state: FSMContext):
    """Обработка отправки домашнего задания"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Отправка ДЗ отменена.", reply_markup=get_main_menu_keyboard(ROLES["STUDENT"]))
            return

        data = await state.get_data()
        submission_type = data['submission_type']
        homework_id = data['homework_id']

        # Получаем содержимое в зависимости от типа
        content_data = ""
        file_id = None

        if submission_type == "text":
            content_data = message.text
        elif submission_type == "voice" and message.voice:
            content_data = "Голосовое сообщение"
            file_id = message.voice.file_id
        elif submission_type == "photo" and message.photo:
            content_data = message.caption or "Фото"
            file_id = message.photo[-1].file_id
        elif submission_type == "file" and message.document:
            content_data = message.document.file_name or "Файл"
            file_id = message.document.file_id
        elif submission_type == "video" and message.video:
            content_data = message.caption or "Видео"
            file_id = message.video.file_id
        else:
            await message.answer("❌ Неверный тип сообщения. Попробуйте еще раз.")
            return

        # Получаем информацию о домашнем задании
        homework = await Database.get_homework_by_id(homework_id)
        if not homework:
            await message.answer("❌ Домашнее задание не найдено.")
            return

        tutor_id = homework[1]

        # Сохраняем отправку ДЗ
        success = await Database.submit_homework(
            student_id=message.from_user.id,
            tutor_id=tutor_id,
            content=HomeworkContent(content_type=submission_type,
                                    content_data=content_data, description=file_id)
        )

        if success:
            # Отправляем уведомление репетитору
            await notification_service.notify_homework_submitted(
                tutor_id,
                message.from_user.full_name or "Ученик",
                content_data[:50] + "..." if len(content_data) > 50 else content_data
            )

            await message.answer(
                "✅ <b>Домашнее задание отправлено!</b>\n\n"
                "📨 Репетитор получил уведомление о вашей работе.\n"
                "Ожидайте проверки и обратной связи.",
                reply_markup=get_main_menu_keyboard(ROLES["STUDENT"])
            )
        else:
            await message.answer(
                "❌ Произошла ошибка при отправке задания.",
                reply_markup=get_main_menu_keyboard(ROLES["STUDENT"])
            )

        await state.clear()

    except Exception as e:
        logger.error(f"❌ Ошибка в process_homework_submission: {e}")
        await message.answer("❌ Произошла ошибка при отправке задания.")


# ИСПРАВЛЕНО: Сообщения
@router.message(F.text == student_menu.MESSAGES)
async def messages_menu(message: Message, state: FSMContext):
    """Меню сообщений для ученика"""
    try:
        if not await check_student_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав ученика.")
            return

        await state.clear()

        # Получаем информацию о репетиторе ученика
        tutor_id = await Database.get_tutor_by_student_id(message.from_user.id)
        if not tutor_id:
            await message.answer(
                "❌ У вас нет назначенного репетитора.",
                reply_markup=get_main_menu_keyboard(ROLES["STUDENT"])
            )
            return

        # Получаем историю сообщений
        messages_history = await Database.get_message_history(message.from_user.id, tutor_id, 10)

        tutor_info = await Database.get_tutor(tutor_id)
        tutor_name = tutor_info[1] if tutor_info else f"Репетитор {tutor_id}"

        messages_text = f"💬 <b>Переписка с {tutor_name}</b>\n\n"

        if messages_history:
            messages_text += "📝 <b>Последние сообщения:</b>\n"
            for msg in reversed(messages_history[-5:]):  # Показываем последние 5
                sender_id, recipient_id, message_type, content, file_id, sent_at, is_read = msg[1:8]

                try:
                    date_obj = datetime.fromisoformat(sent_at.replace(' ', 'T'))
                    formatted_time = date_obj.strftime("%d.%m %H:%M")
                except:
                    formatted_time = sent_at

                sender = "Вы" if sender_id == message.from_user.id else tutor_name
                preview = content[:30] + "..." if len(content) > 30 else content

                messages_text += f"👤 <b>{sender}</b> ({formatted_time})\n"
                messages_text += f"📝 {preview}\n\n"
        else:
            messages_text += "📭 Сообщений пока нет.\n\n"

        messages_text += "💡 Выберите действие:"

        # Создаем клавиатуру
        builder = InlineKeyboardBuilder()
        builder.add(
            InlineKeyboardButton(text="📝 Написать сообщение", callback_data=f"write_to_tutor_{tutor_id}"),
            InlineKeyboardButton(text="📋 Вся история", callback_data=f"full_history_{tutor_id}")
        )
        builder.adjust(1)

        await message.answer(messages_text, reply_markup=builder.as_markup())

    except Exception as e:
        logger.error(f"❌ Ошибка в messages_menu: {e}")
        await message.answer("❌ Произошла ошибка при открытии сообщений.")


@router.callback_query(F.data.startswith("write_to_tutor_"))
async def write_to_tutor(callback: CallbackQuery, state: FSMContext):
    """Написать сообщение репетитору"""
    try:
        tutor_id = int(callback.data.split("_")[3])
        await state.update_data(recipient_id=tutor_id)

        await callback.message.edit_text(
            "📝 <b>Выберите тип сообщени��:</b>",
            reply_markup=get_message_type_keyboard()
        )
        await state.set_state(MessageStates.waiting_for_message_type)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в write_to_tutor: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(MessageStates.waiting_for_message_type, F.data.startswith("msg_"))
async def select_message_type(callback: CallbackQuery, state: FSMContext):
    """Выбор типа сообщения"""
    try:
        message_type = callback.data.split("_")[1]
        await state.update_data(message_type=message_type)

        type_names = {
            "text": "текстовое сообщение",
            "voice": "голосовое сообщение",
            "photo": "фото",
            "file": "файл",
            "video": "видео"
        }

        await callback.message.edit_text(
            f"📝 <b>Отправьте {type_names.get(message_type, 'сообщение')}</b>\n\n"
            f"💡 Просто отправьте сообщение."
        )
        await state.set_state(MessageStates.waiting_for_message_content)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в select_message_type: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.message(MessageStates.waiting_for_message_content)
async def process_message_to_tutor(message: Message, state: FSMContext):
    """ИСПРАВЛЕНО: Обработка сообщения репетитору"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Отправка сообщения отменена.",
                                 reply_markup=get_main_menu_keyboard(ROLES["STUDENT"]))
            return

        data = await state.get_data()
        message_type = data['message_type']
        recipient_id = data['recipient_id']

        # Получаем содержимое в зависимости от типа
        content = ""
        file_id = None

        if message_type == "text":
            content = message.text
        elif message_type == "voice" and message.voice:
            content = "Голосовое сообщение"
            file_id = message.voice.file_id
        elif message_type == "photo" and message.photo:
            content = message.caption or "Фото"
            file_id = message.photo[-1].file_id
        elif message_type == "file" and message.document:
            content = message.document.file_name or "Файл"
            file_id = message.document.file_id
        elif message_type == "video" and message.video:
            content = message.caption or "Видео"
            file_id = message.video.file_id
        else:
            await message.answer("❌ Неверный тип сообщения. Попробуйте еще раз.")
            return

        # Отправляем сообщение
        success = await Database.send_message(
            sender_id=message.from_user.id,
            recipient_id=recipient_id,
            content=content,
            message_type=message_type,
            file_id=file_id
        )

        if success:
            # Отправляем уведомление репетитору
            await notification_service.notify_message_received(
                recipient_id,
                message.from_user.full_name or "Ученик",
                content[:50] + "..." if len(content) > 50 else content
            )

            await message.answer(
                "✅ <b>Сообщение отправлено!</b>\n\n"
                "📨 Репетитор получил уведомление о вашем сообщении.",
                reply_markup=get_main_menu_keyboard(ROLES["STUDENT"])
            )
        else:
            await message.answer(
                "❌ Произошла ошибка при отправке сообщения.",
                reply_markup=get_main_menu_keyboard(ROLES["STUDENT"])
            )

        await state.clear()

    except Exception as e:
        logger.error(f"❌ Ошибка в process_message_to_tutor: {e}")
        await message.answer("❌ Произошла ошибка при отправке сообщения.")


@router.callback_query(F.data.startswith("full_history_"))
async def show_full_message_history(callback: CallbackQuery, state: FSMContext):
    """Показать полную историю сообщений"""
    try:
        tutor_id = int(callback.data.split("_")[2])

        # Получаем полную историю сообщений
        messages_history = await Database.get_message_history(callback.from_user.id, tutor_id, 50)

        tutor_info = await Database.get_tutor(tutor_id)
        tutor_name = tutor_info[1] if tutor_info else f"Репетитор {tutor_id}"

        if not messages_history:
            await callback.message.edit_text(
                f"📭 <b>История сообщений с {tutor_name} пуста.</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                    InlineKeyboardButton(text="📝 Написать сообщение", callback_data=f"write_to_tutor_{tutor_id}")
                ]])
            )
            await callback.answer()
            return

        history_text = f"📋 <b>История сообщений с {tutor_name}</b>\n\n"

        for msg in reversed(messages_history[-20:]):  # Показываем последние 20
            sender_id, recipient_id, message_type, content, file_id, sent_at, is_read = msg[1:8]

            try:
                date_obj = datetime.fromisoformat(sent_at.replace(' ', 'T'))
                formatted_time = date_obj.strftime("%d.%m.%Y %H:%M")
            except:
                formatted_time = sent_at

            sender = "Вы" if sender_id == callback.from_user.id else tutor_name

            history_text += f"👤 <b>{sender}</b> ({formatted_time})\n"
            history_text += f"📝 {content}\n\n"

        # Разбиваем длинное сообщение на части если нужно
        if len(history_text) > 4000:
            parts = [history_text[i:i + 4000] for i in range(0, len(history_text), 4000)]
            for i, part in enumerate(parts):
                if i == len(parts) - 1:  # Последняя часть
                    await callback.message.edit_text(
                        part,
                        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                            InlineKeyboardButton(text="📝 Написать сообщение",
                                                 callback_data=f"write_to_tutor_{tutor_id}")
                        ]])
                    )
                else:
                    await callback.bot.send_message(callback.from_user.id, part)
        else:
            await callback.message.edit_text(
                history_text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                    InlineKeyboardButton(text="📝 Написать сообщение", callback_data=f"write_to_tutor_{tutor_id}")
                ]])
            )

        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в show_full_message_history: {e}")
        await callback.message.edit_text("❌ Произошла ошибка при получении истории.")
        await callback.answer()


# Связаться с репетитором
@router.message(F.text == student_menu.CONTACT)
async def contact_tutor_menu(message: Message, state: FSMContext):
    """Меню связи с репетитором"""
    try:
        if not await check_student_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав ученика.")
            return

        await state.clear()

        # Получаем информацию о репетиторе
        tutor_info = await Database.get_student_tutor_info(message.from_user.id)
        if not tutor_info:
            await message.answer(
                "❌ У вас нет назначенного репетитора.",
                reply_markup=get_main_menu_keyboard(ROLES["STUDENT"])
            )
            return

        tutor_name = tutor_info[1]
        tutor_username = tutor_info[2]

        contact_text = f"""📞 <b>Связь с репетитором</b>

👨‍🏫 <b>Ваш репетитор:</b> {tutor_name}
📱 <b>Username:</b> @{tutor_username or 'не указан'}

💡 <b>Выберите способ связи:</b>"""

        # Создаем клавиатуру
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="💬 Написать в боте",
            callback_data=f"write_to_tutor_{tutor_info[0]}"
        ))

        if tutor_username:
            builder.add(InlineKeyboardButton(
                text="📱 Написать в Telegram",
                url=f"https://t.me/{tutor_username}"
            ))

        builder.adjust(1)

        await message.answer(contact_text, reply_markup=builder.as_markup())

    except Exception as e:
        logger.error(f"❌ Ошибка в contact_tutor_menu: {e}")
        await message.answer("❌ Произошла ошибка при получении контактов репетитора.")


# Обработчики для возврата к спискам
@router.callback_query(F.data == "back_to_lessons")
async def back_to_lessons(callback: CallbackQuery, state: FSMContext):
    """Возврат к списку уроков"""
    try:
        await state.clear()

        # Получаем предстоящие уроки
        lessons = await Database.get_student_upcoming_lessons(callback.from_user.id)

        if not lessons:
            await callback.message.edit_text(
                "📅 <b>У вас пока нет запланированных уроков.</b>"
            )
            await callback.answer()
            return

        await callback.message.edit_text(
            f"📅 <b>Ваши предстоящие уроки ({len(lessons)})</b>",
            reply_markup=await get_student_lessons_keyboard(lessons)
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в back_to_lessons: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()
