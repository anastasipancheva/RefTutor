from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


REPLY_PREFIX = "reply_to_user_"


def reply_sender(data: str) -> int:
    if not data.startswith(REPLY_PREFIX):
        raise ValueError("Ожидался ответ пользователю")
    return int(data[len(REPLY_PREFIX):])


def get_message_actions_keyboard(sender_id: int) -> InlineKeyboardMarkup:
    button = InlineKeyboardButton(text="💬 Ответить", callback_data=f"{REPLY_PREFIX}{sender_id}")
    return InlineKeyboardMarkup(inline_keyboard=[[button]])
