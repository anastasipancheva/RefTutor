"""Запросы переписки используют общее соединение приложения."""
import logging

from database import Database

logger = logging.getLogger(__name__)


class MessageRepository:
    @staticmethod
    async def add_message(sender_id: int, recipient_id: int, content: str, message_type: str = "text",
                          file_id: str = None):
        """Добавление сообщения"""
        try:
            conn = await Database.get_connection()
            await conn.execute("""
                INSERT INTO messages (sender_id, recipient_id, message_type, content, file_id)
                VALUES (?, ?, ?, ?, ?)
            """, (sender_id, recipient_id, message_type, content, file_id))
            await conn.commit()
            logger.info(f"✅ Сообщение добавлено от {sender_id} к {recipient_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка добавления сообщения: {e}")
            return False

    @staticmethod
    async def get_messages_between_users(user1_id: int, user2_id: int):
        """Получение сообщений между двумя пользователями"""
        try:
            conn = await Database.get_connection()
            cursor = await conn.execute("""
                SELECT * FROM messages
                WHERE (sender_id = ? AND recipient_id = ?) OR (sender_id = ? AND recipient_id = ?)
                ORDER BY sent_at ASC
            """, (user1_id, user2_id, user2_id, user1_id))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения сообщений: {e}")
            return []

    @staticmethod
    async def get_recent_messages_for_user(user_id: int):
        """Получение последних сообщений для пользователя"""
        try:
            conn = await Database.get_connection()
            cursor = await conn.execute("""
                SELECT * FROM messages
                WHERE recipient_id = ?
                ORDER BY sent_at DESC
                LIMIT 10
            """, (user_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения последних сообщений: {e}")
            return []

    @staticmethod
    async def get_all_messages(cls):
        """Получение всех сообщений"""
        try:
            conn = await Database.get_connection()
            cursor = await conn.execute("SELECT * FROM messages ORDER BY sent_at DESC")
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения всех сообщений: {e}")
            return []

    @staticmethod
    async def get_conversation_history(tutor_id: int, student_id: int):
        """Получение истории переписки между репетитором и студентом"""
        try:
            conn = await Database.get_connection()
            cursor = await conn.execute("""
                SELECT m.*,
                       sender.full_name as sender_name,
                       recipient.full_name as recipient_name
                FROM messages m
                JOIN users sender ON m.sender_id = sender.id
                JOIN users recipient ON m.recipient_id = recipient.id
                WHERE (m.sender_id = ? AND m.recipient_id = ?)
                   OR (m.sender_id = ? AND m.recipient_id = ?)
                ORDER BY m.sent_at ASC
            """, (tutor_id, student_id, student_id, tutor_id))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения истории переписки: {e}")
            return []

    @staticmethod
    async def get_messages_for_user(user_id: int):
        """Получение сообщений для пользователя"""
        try:
            conn = await Database.get_connection()
            cursor = await conn.execute("""
                SELECT * FROM messages
                WHERE recipient_id = ?
                ORDER BY sent_at DESC
                LIMIT 20
            """, (user_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения сообщений для пользователя: {e}")
            return []
