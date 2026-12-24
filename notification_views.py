"""Тексты и кнопки уведомлений без доступа к БД и сети."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import student_menu


def lesson_added(tutor_name, lesson_datetime):
    message = f"""📅 <b>Новый урок запланирован!</b>

👨‍🏫 <b>Репетитор:</b> {tutor_name}
📅 <b>Дата и время:</b> {lesson_datetime}

💡 Урок добавлен в ваше расписание. Не забудьте подготовиться!"""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="📅 Мое расписание", callback_data="my_schedule"),
        InlineKeyboardButton(text="💬 Написать репетитору", callback_data="write_to_tutor")
    ]])
    return message, reply_markup


def lesson_cancelled(tutor_name, lesson_datetime):
    message = f"""❌ <b>Урок отменен</b>

👨‍🏫 <b>Репетитор:</b> {tutor_name}
📅 <b>Дата и время:</b> {lesson_datetime}

💡 Урок был отменен. Свяжитесь с репетитором для переноса."""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="💬 Написать репетитору", callback_data="write_to_tutor")
    ]])
    return message, reply_markup


def lesson_rescheduled(tutor_name, old_datetime, new_datetime):
    message = f"""🔄 <b>Урок перенесен</b>

👨‍🏫 <b>Репетитор:</b> {tutor_name}
📅 <b>Было:</b> {old_datetime}
📅 <b>Стало:</b> {new_datetime}

💡 Урок перенесен на новое время. Проверьте свое расписание!"""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="📅 Мое расписание", callback_data="my_schedule"),
        InlineKeyboardButton(text="💬 Написать репетитору", callback_data="write_to_tutor")
    ]])
    return message, reply_markup


def tutor_of_student_request(student_name, student_id):
    message = f"""📋 <b>Новая заявка от ученика!</b>

👤 <b>Ученик:</b> {student_name}
🆔 <b>ID:</b> {student_id}

💡 Рассмотрите заявку и примите решение."""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Принять", callback_data=f"accept_{student_id}"),
        InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{student_id}")
    ]])
    return message, reply_markup


def homework_assigned(tutor_name, homework_text):
    message = f"""📚 <b>Новое домашнее задание!</b>

👨‍🏫 <b>От репетитора:</b> {tutor_name}

📝 <b>Задание:</b>
{homework_text}

💡 Выполните задание и отправьте результат через раздел "{student_menu.HOMEWORK}"."""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="📚 Открыть ДЗ", callback_data="my_homework"),
        InlineKeyboardButton(text="💬 Написать репетитору", callback_data="write_to_tutor")
    ]])
    return message, reply_markup


def request_approved(tutor_name):
    message = f"""✅ <b>Ваша заявка принята!</b>

👨‍🏫 <b>Репетитор:</b> {tutor_name}

🎉 Поздравляем! Репетитор принял вашу заявку на обучение.
Теперь вы можете записываться на уроки и получать домашние задания.

💡 Используйте главное меню для управления расписанием и обще��ия с репетитором."""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=student_menu.LESSONS, callback_data="my_schedule"),
        InlineKeyboardButton(text="💬 Написать репетитору", callback_data="write_to_tutor")
    ]])
    return message, reply_markup


def request_rejected(tutor_name):
    message = f"""❌ <b>Заявка отклонена</b>

👨‍🏫 <b>Репетитор:</b> {tutor_name}

К сожалению, репетитор не может принять вас на обучение в данный момент.

💡 Вы можете подать заявку к другим репетиторам через главное меню."""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="👨‍🏫 Найти репетитора", callback_data="find_tutor")
    ]])
    return message, reply_markup


def message_received(sender_name, message_preview):
    message = f"""💬 <b>Новое сообщение!</b>

👤 <b>От:</b> {sender_name}

📝 <b>Сообщение:</b>
{message_preview}

💡 Откройте раздел "{student_menu.MESSAGES}" для ответа."""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="💬 Открыть сообщения", callback_data="open_messages"),
        InlineKeyboardButton(text="💬 Ответить", callback_data=f"reply_to_sender")
    ]])
    return message, reply_markup


def group_lesson_created(tutor_name, group_name, lesson_datetime):
    message = f"""👥 <b>Вы добавлены в группу!</b>

👨‍🏫 <b>Репетитор:</b> {tutor_name}
👥 <b>Группа:</b> {group_name}
📅 <b>Первое занятие:</b> {lesson_datetime}

🎉 Поздравляем! Вы стали участником новой группы.
Все групповые уроки будут отображаться в вашем расписании."""

    reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="📅 Мое расписание", callback_data="my_schedule"),
        InlineKeyboardButton(text="💬 Написать репетитору", callback_data="write_to_tutor")
    ]])
    return message, reply_markup
