from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from database import Database
from constants import ROLES
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


def get_main_menu_keyboard(role: str) -> ReplyKeyboardMarkup:
    """Создание главного меню в зависимости от роли"""
    builder = ReplyKeyboardBuilder()

    if role == ROLES["STUDENT"]:
        builder.add(
            KeyboardButton(text="📅 Мои уроки"),
            KeyboardButton(text="📚 Мои ДЗ"),
            KeyboardButton(text="💬 Сообщения"),
            KeyboardButton(text="📞 Связаться с репетитором"),
            KeyboardButton(text="ℹ️ Помощь")
        )
        builder.adjust(2, 2, 1)
    elif role == ROLES["ADMIN"]:
        builder.add(
            KeyboardButton(text="⚙️ Настроить профиль"),
            KeyboardButton(text="📊 Управление расписанием"),
            KeyboardButton(text="🕐 Свободные окна"),
            KeyboardButton(text="👥 Мои ученики"),
            KeyboardButton(text="💬 Сообщения"),
            KeyboardButton(text="📚 Задать ДЗ"),
            KeyboardButton(text="📋 Заявки учеников"),
            KeyboardButton(text="💰 Управление оплатой"),
            KeyboardButton(text="📈 Статистика"),
            KeyboardButton(text="🏖️ Мои отпуска"),
            KeyboardButton(text="👥 Групповые уроки"),
            KeyboardButton(text="🔔 Настройки напоминаний"),
            KeyboardButton(text="ℹ️ Помощь")
        )
        builder.adjust(2, 2, 2, 2, 2, 2, 1)
    elif role == ROLES["SUPERADMIN"]:
        builder.add(
            KeyboardButton(text="➕ Добавить репетитора"),
            KeyboardButton(text="🗑️ Удалить репетитора"),
            KeyboardButton(text="👥 Управление ролями"),
            KeyboardButton(text="📊 Статистика системы"),
            KeyboardButton(text="📋 Список репетиторов"),
            KeyboardButton(text="⚙️ Настройки системы"),
            KeyboardButton(text="➕ Добавить администратора"),
            KeyboardButton(text="🗑️ Удалить администратора"),
            KeyboardButton(text="🏠 Главное меню"),
            KeyboardButton(text="ℹ️ Помощь")
        )
        builder.adjust(2, 2, 2, 1)

    return builder.as_markup(resize_keyboard=True)


def get_admin_menu_keyboard() -> ReplyKeyboardMarkup:
    """Создание меню администратора/репетитора"""
    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(text="⚙️ Настроить профиль"),
        KeyboardButton(text="📊 Управление расписанием"),
        KeyboardButton(text="🕐 Свободные окна"),
        KeyboardButton(text="👥 Мои ученики"),
        KeyboardButton(text="💬 Сообщения"),
        KeyboardButton(text="📚 Задать ДЗ"),
        KeyboardButton(text="📋 Заявки учеников"),
        KeyboardButton(text="💰 Управление оплатой"),
        KeyboardButton(text="📈 Статистика"),
        KeyboardButton(text="🏖️ Мои отпуска"),
        KeyboardButton(text="👥 Групповые уроки"),
        KeyboardButton(text="🔔 Настройки напоминаний"),
        KeyboardButton(text="🏠 Главное меню"),
        KeyboardButton(text="ℹ️ Помощь")
    )
    builder.adjust(2, 2, 2, 2, 2, 2, 2)
    return builder.as_markup(resize_keyboard=True)


def get_superadmin_menu_keyboard() -> ReplyKeyboardMarkup:
    """Создание меню суперадмина"""
    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(text="➕ Добавить репетитора"),
        KeyboardButton(text="🗑️ Удалить репетитора"),
        KeyboardButton(text="➕ Добавить администратора"),
        KeyboardButton(text="🗑️ Удалить администратора"),
        KeyboardButton(text="👥 Управление ролями"),
        KeyboardButton(text="📊 Статистика системы"),
        KeyboardButton(text="📋 Список репетиторов"),
        KeyboardButton(text="⚙️ Настройки системы"),
        KeyboardButton(text="🏠 Главное меню"),
        KeyboardButton(text="ℹ️ Помощь")
    )
    builder.adjust(2, 2, 2, 2)
    return builder.as_markup(resize_keyboard=True)


def get_free_slots_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура для управления свободными окнами"""
    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(text="➕ Добавить окно"),
        KeyboardButton(text="📋 Показать все окна"),
        KeyboardButton(text="🗑️ Удалить окно"),
        KeyboardButton(text="🏠 Главное меню")
    )
    builder.adjust(2, 2)
    return builder.as_markup(resize_keyboard=True)


def get_group_lessons_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура для групповых уроков"""
    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(text="➕ Создать группу"),
        KeyboardButton(text="📋 Мои группы"),
        KeyboardButton(text="📅 Расписание групп"),
        KeyboardButton(text="📝 ДЗ для группы"),
        KeyboardButton(text="🏠 Главное меню")
    )
    builder.adjust(2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


async def get_tutors_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры с доступными репетиторами"""
    try:
        tutors = await Database.get_all_tutors()
        builder = InlineKeyboardBuilder()

        if tutors:
            for tutor in tutors:
                tutor_name = tutor[1]  # name
                tutor_subjects = tutor[3] if tutor[3] else "Не указано"  # subjects
                button_text = f"👨‍🏫 {tutor_name} - 📚 {tutor_subjects}"
                builder.add(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"select_tutor_{tutor[0]}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="😔 Нет доступных репетиторов",
                callback_data="no_tutors"
            ))

        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры репетиторов: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


async def get_students_keyboard(tutor_id: int, action: str = "select",
                                include_archived: bool = False) -> InlineKeyboardMarkup:
    """Создание клавиатуры с учениками репетитора"""
    try:
        students = await Database.get_tutor_students(tutor_id, include_archived)
        builder = InlineKeyboardBuilder()

        if students:
            for student in students:
                student_id, username, first_name, role = student
                if role != "archived" or include_archived:
                    name = first_name or username or f"Ученик {student_id}"
                    status = " (архив)" if role == "archived" else ""
                    builder.add(InlineKeyboardButton(
                        text=f"👤 {name}{status}",
                        callback_data=f"{action}_student_{student_id}"
                    ))
            builder.adjust(1)
        else:
            text = "😔 Нет учеников в архиве" if include_archived else "😔 Нет активных учеников"
            builder.add(InlineKeyboardButton(
                text=text,
                callback_data="no_students"
            ))

        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры учеников: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


def get_student_actions_keyboard(student_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры действий с учеником"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📅 Расписание", callback_data=f"student_schedule_{student_id}"),
        InlineKeyboardButton(text="📚 ДЗ", callback_data=f"student_homework_{student_id}"),
        InlineKeyboardButton(text="💬 Сообщения", callback_data=f"student_messages_{student_id}"),
        InlineKeyboardButton(text="💰 Оплата", callback_data=f"student_payment_{student_id}"),
        InlineKeyboardButton(text="📊 Статистика", callback_data=f"student_stats_{student_id}"),
        InlineKeyboardButton(text="⚙️ Настройки", callback_data=f"student_settings_{student_id}"),
        InlineKeyboardButton(text="🗂️ Архивировать", callback_data=f"archive_student_{student_id}"),
        InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"delete_student_{student_id}")
    )
    builder.adjust(2, 2, 2, 2)
    return builder.as_markup()


def get_lesson_actions_keyboard(lesson_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры действий с уроком"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="🔄 Перенести", callback_data=f"reschedule_lesson_{lesson_id}"),
        InlineKeyboardButton(text="❌ Отменить", callback_data=f"cancel_lesson_{lesson_id}"),
        InlineKeyboardButton(text="✅ Отметить проведенным", callback_data=f"complete_lesson_{lesson_id}"),
        InlineKeyboardButton(text="💰 Оплата", callback_data=f"lesson_payment_{lesson_id}")
    )
    builder.adjust(2, 2)
    return builder.as_markup()


def get_homework_actions_keyboard(homework_id: int, is_student: bool = False) -> InlineKeyboardMarkup:
    """Создание клавиатуры действий с ДЗ"""
    builder = InlineKeyboardBuilder()

    if is_student:
        builder.add(
            InlineKeyboardButton(text="📝 Сдать работу", callback_data=f"submit_homework_{homework_id}"),
            InlineKeyboardButton(text="📋 Подробности", callback_data=f"homework_details_{homework_id}")
        )
    else:
        builder.add(
            InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"edit_homework_{homework_id}"),
            InlineKeyboardButton(text="✅ Отметить выполненным", callback_data=f"complete_homework_{homework_id}"),
            InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"delete_homework_{homework_id}")
        )
    builder.adjust(2, 1)
    return builder.as_markup()


def get_days_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры с днями недели"""
    builder = InlineKeyboardBuilder()
    days = [
        ("Понедельник", 1), ("Вторник", 2), ("Среда", 3), ("Четверг", 4),
        ("Пятница", 5), ("Суббота", 6), ("Воскресенье", 7)
    ]

    for day_name, day_num in days:
        builder.add(InlineKeyboardButton(
            text=f"📅 {day_name}",
            callback_data=f"day_{day_num}"
        ))
    builder.adjust(1)
    return builder.as_markup()


def get_weekdays_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры с днями недели"""
    return get_days_keyboard()


def get_time_slots_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры с временными слотами"""
    builder = InlineKeyboardBuilder()
    time_slots = [
        "08:00", "09:00", "10:00", "11:00", "12:00", "13:00",
        "14:00", "15:00", "16:00", "17:00", "18:00", "19:00", "20:00"
    ]

    for time_slot in time_slots:
        builder.add(InlineKeyboardButton(
            text=f"🕐 {time_slot}",
            callback_data=f"time_{time_slot}"
        ))
    builder.adjust(3)
    return builder.as_markup()


def get_confirmation_keyboard(callback_prefix: str, item_id: int = None) -> InlineKeyboardMarkup:
    """Создание клавиатуры подтверждения действия"""
    builder = InlineKeyboardBuilder()

    if item_id is not None:
        yes_callback = f"{callback_prefix}_yes_{item_id}"
        no_callback = f"{callback_prefix}_no_{item_id}"
    else:
        yes_callback = f"{callback_prefix}_yes"
        no_callback = f"{callback_prefix}_no"

    builder.add(
        InlineKeyboardButton(text="✅ Да", callback_data=yes_callback),
        InlineKeyboardButton(text="❌ Нет", callback_data=no_callback)
    )
    return builder.as_markup()


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Создание клавиатуры с кнопкой отмены"""
    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(text="❌ Отмена"),
        KeyboardButton(text="🏠 Главное меню")
    )
    return builder.as_markup(resize_keyboard=True)


def get_cancel_button() -> ReplyKeyboardMarkup:
    """Создание клавиатуры с кнопкой отмены"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="❌ Отмена"))
    return builder.as_markup(resize_keyboard=True)


async def get_available_slots_keyboard(tutor_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры со свободными слотами"""
    try:
        slots = await Database.get_available_slots(tutor_id)
        builder = InlineKeyboardBuilder()

        if slots:
            for slot in slots:
                slot_id, tutor_id, slot_date, slot_time, duration, is_booked = slot
                try:
                    date_obj = datetime.strptime(slot_date, "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%d.%m.%Y")
                    day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date_obj.weekday()]
                    slot_text = f"📅 {formatted_date} ({day_name}) 🕐 {slot_time}"
                except:
                    slot_text = f"📅 {slot_date} 🕐 {slot_time}"

                builder.add(InlineKeyboardButton(
                    text=slot_text,
                    callback_data=f"slot_{slot_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="😔 Нет свободных слотов",
                callback_data="no_slots"
            ))

        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры слотов: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


def get_add_slot_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры для добавления слота"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="➕ Добавить свободное окно",
        callback_data="add_slot"
    ))
    return builder.as_markup()


def get_student_schedule_keyboard(student_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры для работы с учеником"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="💬 История сообщений", callback_data=f"view_messages_{student_id}"),
        InlineKeyboardButton(text="📝 Написать", callback_data=f"send_message_{student_id}"),
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_students")
    )
    builder.adjust(2, 1)
    return builder.as_markup()


def get_message_history_keyboard(student_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры для истории сообщений"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📝 Написать сообщение", callback_data=f"send_message_{student_id}"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data=f"view_messages_{student_id}"),
        InlineKeyboardButton(text="🔙 К ученику", callback_data=f"student_{student_id}")
    )
    builder.adjust(2, 1)
    return builder.as_markup()


def get_homework_content_keyboard(include_cancel: bool = False) -> InlineKeyboardMarkup:
    """Создание клавиатуры для выбора типа контента ДЗ"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📝 Текст", callback_data="hw_text"),
        InlineKeyboardButton(text="🎤 Голосовое сообщение", callback_data="hw_voice"),
        InlineKeyboardButton(text="📷 Фото", callback_data="hw_photo"),
        InlineKeyboardButton(text="📁 Файл", callback_data="hw_file"),
        InlineKeyboardButton(text="🎥 Видео", callback_data="hw_video")
    )
    if include_cancel:
        builder.add(InlineKeyboardButton(text="❌ Отмена", callback_data="hw_cancel"))
    builder.adjust(1)
    return builder.as_markup()


def get_student_homework_content_keyboard(include_cancel: bool = False) -> InlineKeyboardMarkup:
    """Создание клавиатуры для выбора типа контента ДЗ для ученика"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📝 Текст", callback_data="submit_text"),
        InlineKeyboardButton(text="📷 Фото", callback_data="submit_photo"),
        InlineKeyboardButton(text="📁 Файл", callback_data="submit_file"),
        InlineKeyboardButton(text="🎤 Голосовое", callback_data="submit_voice"),
        InlineKeyboardButton(text="🎥 Видео", callback_data="submit_video")
    )
    if include_cancel:
        builder.add(InlineKeyboardButton(text="❌ Отмена", callback_data="submit_cancel"))
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def get_reminder_dates_keyboard(include_cancel: bool = False) -> InlineKeyboardMarkup:
    """Создание клавиатуры с датами для напоминаний"""
    builder = InlineKeyboardBuilder()
    today = datetime.now()

    builder.add(
        InlineKeyboardButton(text="📅 Сегодня", callback_data=f"remind_{today.strftime('%Y-%m-%d')}"),
        InlineKeyboardButton(text="📅 Завтра",
                             callback_data=f"remind_{(today + timedelta(days=1)).strftime('%Y-%m-%d')}"),
        InlineKeyboardButton(text="📅 Через 3 дня",
                             callback_data=f"remind_{(today + timedelta(days=3)).strftime('%Y-%m-%d')}"),
        InlineKeyboardButton(text="📅 Через неделю",
                             callback_data=f"remind_{(today + timedelta(weeks=1)).strftime('%Y-%m-%d')}")
    )

    if include_cancel:
        builder.add(
            InlineKeyboardButton(text="🚫 Не напоминать", callback_data="no_reminder"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="remind_cancel")
        )
    builder.adjust(1)
    return builder.as_markup()


def get_reminder_options_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры с опциями напоминаний"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="🔔 За 1 час", callback_data="remind_1h"),
        InlineKeyboardButton(text="🔔 За 2 часа", callback_data="remind_2h"),
        InlineKeyboardButton(text="🔔 За 1 день", callback_data="remind_1d"),
        InlineKeyboardButton(text="🔔 За 3 дня", callback_data="remind_3d"),
        InlineKeyboardButton(text="🚫 Не напоминать", callback_data="no_reminder")
    )
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def get_new_lesson_date_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры для выбора новой даты урока"""
    builder = InlineKeyboardBuilder()
    today = datetime.now()

    # Добавляем следующие 7 дней
    for i in range(1, 8):
        date = today + timedelta(days=i)
        day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date.weekday()]
        formatted_date = date.strftime("%d.%m.%Y")
        button_text = f"📅 {day_name} {formatted_date}"
        builder.add(InlineKeyboardButton(
            text=button_text,
            callback_data=f"new_date_{date.strftime('%Y-%m-%d')}"
        ))

    builder.add(InlineKeyboardButton(
        text="📅 Выбрать другую дату",
        callback_data="custom_date"
    ))
    builder.adjust(1)
    return builder.as_markup()


async def get_student_requests_keyboard(requests: list) -> InlineKeyboardMarkup:
    """Создание клавиатуры с заявками учеников"""
    builder = InlineKeyboardBuilder()

    if requests:
        for request in requests:
            req_id, student_id, tutor_id, status, requested_at, student_name, student_username = request
            name = student_name or student_username or f"Ученик {student_id}"
            try:
                date_obj = datetime.fromisoformat(requested_at.replace(' ', 'T'))
                formatted_date = date_obj.strftime("%d.%m.%Y %H:%M")
            except:
                formatted_date = requested_at

            button_text = f"👨‍🎓 {name}\n📅 {formatted_date}"
            builder.add(InlineKeyboardButton(
                text=button_text,
                callback_data=f"request_{req_id}"
            ))
        builder.adjust(1)
    else:
        builder.add(InlineKeyboardButton(
            text="📭 Нет новых заявок",
            callback_data="no_requests"
        ))

    return builder.as_markup()


def get_request_decision_keyboard(request_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры для принятия/отклонения заявки"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="✅ Принять", callback_data=f"accept_{request_id}"),
        InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{request_id}")
    )
    return builder.as_markup()


def get_message_type_keyboard(include_cancel: bool = False) -> InlineKeyboardMarkup:
    """Создание клавиатуры типов сообщений"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📝 Текст", callback_data="msg_text"),
        InlineKeyboardButton(text="🎤 Голосовое сообщение", callback_data="msg_voice"),
        InlineKeyboardButton(text="📷 Фото", callback_data="msg_photo"),
        InlineKeyboardButton(text="📁 Файл", callback_data="msg_file"),
        InlineKeyboardButton(text="🎥 Видео", callback_data="msg_video")
    )
    if include_cancel:
        builder.add(InlineKeyboardButton(text="❌ Отмена", callback_data="msg_cancel"))
    builder.adjust(2, 2)
    return builder.as_markup()


def get_message_actions_keyboard(sender_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры для действий с сообщением"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="💬 Ответить",
        callback_data=f"reply_to_user_{sender_id}"
    ))
    return builder.as_markup()


def get_payment_status_keyboard(lesson_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры для изменения статуса оплаты урока"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="✅ Оплачено", callback_data=f"payment_paid_{lesson_id}"),
        InlineKeyboardButton(text="❌ Не оплачено", callback_data=f"payment_unpaid_{lesson_id}")
    )
    return builder.as_markup()


def get_statistics_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры для выбора периода статистики"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="📊 Текущий месяц",
        callback_data="stats_current"
    ))
    return builder.as_markup()


async def get_lessons_keyboard(lessons: list, prefix: str = "lesson") -> InlineKeyboardMarkup:
    """Создание клавиатуры с уроками"""
    return await get_student_lessons_keyboard(lessons)


async def get_homework_keyboard(homework_list: list, prefix: str = "homework") -> InlineKeyboardMarkup:
    """Создание клавиатуры с домашними заданиями"""
    return await get_student_homework_list_keyboard(homework_list)


async def get_homework_submissions_keyboard(submissions: list) -> InlineKeyboardMarkup:
    """Создание клавиатуры с отправленными ДЗ"""
    try:
        builder = InlineKeyboardBuilder()
        if submissions:
            for submission in submissions:
                submission_id, student_id, tutor_id, homework_id, content_type, content_data, description, submitted_at, is_checked, grade, feedback, full_name, username = submission

                student_name = full_name or username or f"Ученик {student_id}"
                try:
                    date_obj = datetime.fromisoformat(submitted_at.replace(' ', 'T'))
                    formatted_date = date_obj.strftime("%d.%m.%Y %H:%M")
                except:
                    formatted_date = submitted_at

                status = "✅ Проверено" if is_checked else "⏳ На проверке"
                button_text = f"👨‍🎓 {student_name}\n📅 {formatted_date}\n{status}"

                builder.add(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"check_submission_{submission_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="📚 Нет отправленных работ",
                callback_data="no_submissions"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры отправленных ДЗ: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


def get_vacation_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура для управления отпусками"""
    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(text="➕ Добавить отпуск"),
        KeyboardButton(text="📋 Мои отпуска"),
        KeyboardButton(text="✏️ Редактировать отпуск"),
        KeyboardButton(text="🗑️ Удалить отпуск"),
        KeyboardButton(text="🏠 Главное меню")
    )
    builder.adjust(2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


async def get_lessons_for_reschedule_keyboard(lessons: list) -> InlineKeyboardMarkup:
    """Создание клавиатуры с уроками для переноса"""
    try:
        builder = InlineKeyboardBuilder()
        if lessons:
            for lesson in lessons:
                lesson_id, lesson_date, lesson_time, status, payment_status = lesson
                try:
                    date_obj = datetime.strptime(lesson_date, "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%d.%m.%Y")
                    day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date_obj.weekday()]
                    button_text = f"📅 {formatted_date} ({day_name}) 🕐 {lesson_time}"
                except:
                    button_text = f"📅 {lesson_date} 🕐 {lesson_time}"

                builder.add(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"reschedule_lesson_{lesson_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="📅 Нет уроков для переноса",
                callback_data="no_lessons_to_reschedule"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры уроков для переноса: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


async def get_students_for_deletion_keyboard(tutor_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры с учениками для удаления"""
    try:
        students = await Database.get_tutor_students(tutor_id)
        builder = InlineKeyboardBuilder()
        if students:
            active_students = [s for s in students if s[3] != 'archived']
            if active_students:
                for student in active_students:
                    student_id, username, first_name, status = student
                    name = first_name or username or f"Ученик {student_id}"
                    builder.add(InlineKeyboardButton(
                        text=f"🗑️ {name}",
                        callback_data=f"delete_student_{student_id}"
                    ))
                builder.adjust(1)
            else:
                builder.add(InlineKeyboardButton(
                    text="👥 Нет активных учеников для удаления",
                    callback_data="no_active_students"
                ))
        else:
            builder.add(InlineKeyboardButton(
                text="👥 У вас нет учеников",
                callback_data="no_students_to_delete"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры удаления учеников: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


async def get_archived_students_keyboard(tutor_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры с архивированными учениками"""
    try:
        students = await Database.get_tutor_students(tutor_id, include_archived=True)
        archived_students = [s for s in students if len(s) > 3 and s[3] == 'archived']
        builder = InlineKeyboardBuilder()
        if archived_students:
            for student in archived_students:
                student_id, username, first_name, status = student
                name = first_name or username or f"Ученик {student_id}"
                builder.add(InlineKeyboardButton(
                    text=f"📤 {name}",
                    callback_data=f"unarchive_{student_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="📁 В архиве нет учеников",
                callback_data="no_archived_students"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры архивированных учеников: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


async def get_payment_lessons_keyboard(tutor_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры со списком уроков для управления оплатой"""
    try:
        # Получаем уроки для управления оплатой (заглушка, так как метод не реализован в Database)
        lessons = []  # await Database.get_payment_lessons(tutor_id)
        builder = InlineKeyboardBuilder()
        if lessons:
            for lesson in lessons:
                lesson_id, lesson_date, lesson_time, student_name, student_username, payment_status = lesson
                name = student_name or student_username or "Неизвестный ученик"
                status_emoji = "✅" if payment_status == "paid" else "❌"
                try:
                    date_obj = datetime.strptime(lesson_date, "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%d.%m.%Y")
                except:
                    formatted_date = lesson_date
                button_text = f"{status_emoji} {formatted_date} {lesson_time} - {name}"
                builder.add(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"manage_payment_{lesson_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="📚 Нет уроков для управления оплатой",
                callback_data="no_payment_lessons"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры уроков для оплаты: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


async def get_tutor_groups_keyboard(tutor_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры со списком групп репетитора"""
    try:
        groups = await Database.get_tutor_groups(tutor_id)
        builder = InlineKeyboardBuilder()
        if groups:
            for group in groups:
                group_id, tutor_id, name, description = group[:4]
                button_text = f"👥 {name}"
                if description:
                    button_text += f"\n📝 {description[:30]}..."
                builder.add(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"view_group_{group_id}"
                ))
            builder.adjust(1)
        builder.add(InlineKeyboardButton(
            text="➕ Создать новую группу",
            callback_data="create_group"
        ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры групп: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


async def get_vacations_keyboard(tutor_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры с отпусками"""
    try:
        vacations = await Database.get_vacation_periods(tutor_id)
        builder = InlineKeyboardBuilder()
        if vacations:
            for vacation in vacations:
                vacation_id, tutor_id, start_date, end_date, reason, is_active, created_at = vacation
                vacation_text = f"🏖️ {start_date} - {end_date}"
                if reason:
                    vacation_text += f" ({reason})"
                builder.add(InlineKeyboardButton(
                    text=vacation_text,
                    callback_data=f"vacation_{vacation_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="😔 Нет отпусков",
                callback_data="no_vacations"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры отпусков: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


def get_vacation_actions_keyboard(vacation_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры действий с отпуском"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"edit_vacation_{vacation_id}"),
        InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"delete_vacation_{vacation_id}"),
        InlineKeyboardButton(text="📋 Подробности", callback_data=f"vacation_details_{vacation_id}"),
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_vacations")
    )
    builder.adjust(2, 2)
    return builder.as_markup()


def get_archive_actions_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры действий с архивом"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="👥 Показать архив", callback_data="show_archive"),
        InlineKeyboardButton(text="📤 Восстановить ученика", callback_data="restore_student"),
        InlineKeyboardButton(text="🗑️ Удалить из архива", callback_data="delete_from_archive"),
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_students")
    )
    builder.adjust(2, 2)
    return builder.as_markup()


async def get_student_lessons_keyboard(lessons: list) -> InlineKeyboardMarkup:
    """Создание клавиатуры с уроками студента"""
    try:
        builder = InlineKeyboardBuilder()
        if lessons:
            for lesson in lessons:
                lesson_id, lesson_date, lesson_time, status, payment_status = lesson[:5]
                try:
                    date_obj = datetime.strptime(lesson_date, "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%d.%m.%Y")
                    day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date_obj.weekday()]
                    button_text = f"📅 {formatted_date} ({day_name}) 🕐 {lesson_time}"
                except:
                    button_text = f"📅 {lesson_date} 🕐 {lesson_time}"

                # Добавляем статус урока
                if status == "completed":
                    button_text += " ✅"
                elif status == "cancelled":
                    button_text += " ❌"
                elif status == "scheduled":
                    button_text += " ⏰"

                builder.add(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"lesson_details_{lesson_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="📅 Нет запланированных уроков",
                callback_data="no_lessons"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры уроков студента: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


async def get_student_homework_list_keyboard(homework_list: list) -> InlineKeyboardMarkup:
    """Создание клавиатуры со списком домашних заданий студента"""
    try:
        builder = InlineKeyboardBuilder()
        if homework_list:
            for homework in homework_list:
                homework_id, title, description, due_date, status, created_at = homework[:6]

                # Форматируем дату сдачи
                try:
                    if due_date:
                        date_obj = datetime.strptime(due_date, "%Y-%m-%d")
                        formatted_date = date_obj.strftime("%d.%m.%Y")
                        button_text = f"📚 {title}\n📅 до {formatted_date}"
                    else:
                        button_text = f"📚 {title}"
                except:
                    button_text = f"📚 {title}"

                # Добавляем статус ДЗ
                if status == "completed":
                    button_text += " ✅"
                elif status == "submitted":
                    button_text += " 📤"
                elif status == "overdue":
                    button_text += " ⏰"
                else:
                    button_text += " 📝"

                builder.add(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"homework_details_{homework_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="📚 Нет домашних заданий",
                callback_data="no_homework"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры ДЗ студента: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


def get_student_homework_actions_keyboard(homework_id: int) -> InlineKeyboardMarkup:
    """Создание клавиатуры действий с домашним заданием для студента"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📝 Сдать работу", callback_data=f"submit_homework_{homework_id}"),
        InlineKeyboardButton(text="📋 Подробности", callback_data=f"homework_details_{homework_id}"),
        InlineKeyboardButton(text="❓ Задать вопрос", callback_data=f"ask_question_{homework_id}"),
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_homework_list")
    )
    builder.adjust(2, 2)
    return builder.as_markup()


def get_contact_tutor_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры для связи с репетитором"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="💬 Написать сообщение", callback_data="send_message_to_tutor"),
        InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask_tutor_question"),
        InlineKeyboardButton(text="📞 Запросить звонок", callback_data="request_call"),
        InlineKeyboardButton(text="📅 Записаться на урок", callback_data="book_lesson")
    )
    builder.adjust(2, 2)
    return builder.as_markup()


async def get_tutors_for_deletion_keyboard(tutors: list) -> InlineKeyboardMarkup:
    """Создание клавиатуры с репетиторами для удаления"""
    try:
        builder = InlineKeyboardBuilder()
        if tutors:
            for tutor in tutors:
                tutor_id, name, username, subjects, cost, link = tutor
                button_text = f"🗑️ {name}"
                if subjects:
                    button_text += f"\n📚 {subjects}"
                builder.add(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"delete_tutor_{tutor_id}"
                ))
            builder.adjust(1)
        else:
            builder.add(InlineKeyboardButton(
                text="😔 Нет репетиторов для удаления",
                callback_data="no_tutors_to_delete"
            ))
        return builder.as_markup()
    except Exception as e:
        logger.error(f"❌ Ошибка создания клавиатуры удаления репетиторов: {e}")
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(
            text="❌ Ошибка загрузки",
            callback_data="error"
        ))
        return builder.as_markup()


def get_role_selection_keyboard() -> InlineKeyboardMarkup:
    """Создание клавиатуры выбора роли"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="👨‍🎓 Ученик", callback_data="role_student"),
        InlineKeyboardButton(text="👨‍🏫 Репетитор", callback_data="role_admin"),
        InlineKeyboardButton(text="👑 Суперадмин", callback_data="role_superadmin"),
        InlineKeyboardButton(text="❌ Отмена", callback_data="role_cancel")
    )
    builder.adjust(1)
    return builder.as_markup()
