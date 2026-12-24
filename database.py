from tutor_profile import TutorProfile
try:
    import aiosqlite

    ASYNC_DB = True
except ImportError:
    import sqlite3

    ASYNC_DB = False
    print("⚠️ aiosqlite не найден, используется синхронный sqlite3. Установите: pip install aiosqlite")

import logging
from datetime import datetime, timedelta
from constants import ROLES, LESSON_STATUSES, PAYMENT_STATUSES, HOMEWORK_STATUSES, REQUEST_STATUSES

logger = logging.getLogger(__name__)


class Database:
    _db_path = "tutor_bot.db"
    _connection = None

    @classmethod
    async def get_connection(cls):
        """Получение соединения с базой данных"""
        if cls._connection is None:
            if ASYNC_DB:
                cls._connection = await aiosqlite.connect(cls._db_path)
            else:
                cls._connection = sqlite3.connect(cls._db_path)
            cls._connection.row_factory = sqlite3.Row if not ASYNC_DB else aiosqlite.Row
        return cls._connection

    @classmethod
    async def init_db(cls):
        """Инициализация базы данных"""
        try:
            conn = await cls.get_connection()

            # Создание таблицы пользователей
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    tutor_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_archived BOOLEAN DEFAULT FALSE,
                    balance REAL DEFAULT 0.0,
                    timezone TEXT DEFAULT 'MSK+0',
                    subject TEXT,
                    age INTEGER,
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id)
                )
            ''')

            # Создание таблицы репетиторов
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS tutors (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    username TEXT,
                    subjects TEXT,
                    cost_per_hour REAL,
                    telegram_link TEXT,
                    bio TEXT,
                    photo_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE,
                    timezone TEXT DEFAULT 'MSK+0'
                )
            ''')

            # Создание таблицы уроков
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS lessons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    tutor_id INTEGER NOT NULL,
                    lesson_date TEXT NOT NULL,
                    lesson_time TEXT NOT NULL,
                    duration INTEGER DEFAULT 60,
                    status TEXT DEFAULT 'scheduled',
                    cost REAL,
                    payment_status TEXT DEFAULT 'pending',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES users (id),
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id)
                )
            ''')

            # ИСПРАВЛЕНО: Создание таблицы домашних заданий с правильными колонками
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS homework (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    tutor_id INTEGER NOT NULL,
                    content_type TEXT DEFAULT 'text',
                    content_data TEXT NOT NULL,
                    description TEXT,
                    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    reminder_date TEXT,
                    reminder_time TEXT,
                    is_completed BOOLEAN DEFAULT FALSE,
                    FOREIGN KEY (student_id) REFERENCES users (id),
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id)
                )
            ''')

            # ИСПРАВЛЕНО: Проверяем и добавляем недостающие колонки в homework
            cursor = await conn.execute("PRAGMA table_info(homework)")
            columns = await cursor.fetchall()
            column_names = [col[1] for col in columns]

            if 'content_type' not in column_names:
                logger.info("Добавляем недостающую колонку content_type в таблицу homework")
                await conn.execute("ALTER TABLE homework ADD COLUMN content_type TEXT DEFAULT 'text'")

            if 'content_data' not in column_names:
                logger.info("Добавляем недостающую колонку content_data в таблицу homework")
                await conn.execute("ALTER TABLE homework ADD COLUMN content_data TEXT")
                # Копируем данные из старой колонки content если она существует
                if 'content' in column_names:
                    await conn.execute("UPDATE homework SET content_data = content WHERE content_data IS NULL")

            if 'is_completed' not in column_names:
                logger.info("Добавляем недостающую колонку is_completed в таблицу homework")
                await conn.execute("ALTER TABLE homework ADD COLUMN is_completed BOOLEAN DEFAULT FALSE")

            # Создание таблицы отправленных ДЗ
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS homework_submissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    tutor_id INTEGER NOT NULL,
                    homework_id INTEGER,
                    content_type TEXT DEFAULT 'text',
                    content_data TEXT NOT NULL,
                    description TEXT,
                    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_checked BOOLEAN DEFAULT FALSE,
                    grade TEXT,
                    feedback TEXT,
                    FOREIGN KEY (student_id) REFERENCES users (id),
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id),
                    FOREIGN KEY (homework_id) REFERENCES homework (id)
                )
            ''')

            # ИСПРАВЛЕНО: Создание таблицы сообщений с правильными колонками
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender_id INTEGER NOT NULL,
                    recipient_id INTEGER NOT NULL,
                    message_type TEXT DEFAULT 'text',
                    content TEXT NOT NULL,
                    file_id TEXT,
                    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_read BOOLEAN DEFAULT FALSE,
                    reply_to_id INTEGER,
                    FOREIGN KEY (sender_id) REFERENCES users (id),
                    FOREIGN KEY (recipient_id) REFERENCES users (id),
                    FOREIGN KEY (reply_to_id) REFERENCES messages (id)
                )
            ''')

            # ИСПРАВЛЕНО: Проверяем и добавляем недостающие колонки в messages
            cursor = await conn.execute("PRAGMA table_info(messages)")
            columns = await cursor.fetchall()
            column_names = [col[1] for col in columns]

            if 'file_id' not in column_names:
                logger.info("Добавляем недостающую колонку file_id в таблицу messages")
                await conn.execute("ALTER TABLE messages ADD COLUMN file_id TEXT")

            # Создание таблицы заявок учеников
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS student_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    tutor_id INTEGER NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP,
                    notes TEXT,
                    FOREIGN KEY (student_id) REFERENCES users (id),
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id)
                )
            ''')

            # Создание таблицы свободных слотов
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS available_slots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tutor_id INTEGER NOT NULL,
                    slot_date TEXT NOT NULL,
                    slot_time TEXT NOT NULL,
                    duration INTEGER DEFAULT 60,
                    is_booked BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id)
                )
            ''')

            # Создание таблицы отпусков
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS vacation_periods (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tutor_id INTEGER NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    reason TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id)
                )
            ''')

            # ДОБАВЛЕНО: Создание таблицы групп
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS groups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tutor_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE,
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id)
                )
            ''')

            # ДОБАВЛЕНО: Создание таблицы участников групп
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS group_members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    group_id INTEGER NOT NULL,
                    student_id INTEGER NOT NULL,
                    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE,
                    FOREIGN KEY (group_id) REFERENCES groups (id),
                    FOREIGN KEY (student_id) REFERENCES users (id)
                )
            ''')

            # ДОБАВЛЕНО: Создание таблицы стандартного расписания
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS standard_schedule (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tutor_id INTEGER NOT NULL,
                    student_id INTEGER NOT NULL,
                    day_of_week INTEGER NOT NULL,
                    lesson_time TEXT NOT NULL,
                    duration INTEGER DEFAULT 60,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (tutor_id) REFERENCES tutors (id),
                    FOREIGN KEY (student_id) REFERENCES users (id)
                )
            ''')

            # ДОБАВЛЕНО: Создание таблицы настроек уведомлений
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS notification_settings (
                    user_id INTEGER PRIMARY KEY,
                    lesson_reminder BOOLEAN DEFAULT TRUE,
                    payment_reminder BOOLEAN DEFAULT TRUE,
                    homework_reminder BOOLEAN DEFAULT TRUE,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')

            # Проверяем и добавляем колонку age в таблицу users
            cursor = await conn.execute("PRAGMA table_info(users)")
            columns = await cursor.fetchall()
            column_names = [col[1] for col in columns]

            if 'age' not in column_names:
                logger.info("Добавляем недостающую колонку age в таблицу users")
                await conn.execute("ALTER TABLE users ADD COLUMN age INTEGER")

            await conn.commit()
            logger.info("✅ База данных успешно инициализирована")
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации базы данных: {e}")
            raise

    @classmethod
    async def close(cls):
        """Закрытие соединения с базой данных"""
        if cls._connection:
            await cls._connection.close()
            cls._connection = None

    # Методы для работы с пользователями
    @classmethod
    async def add_user(cls, user_id: int, username: str, full_name: str, role: str, tutor_id: int = None,
                       timezone: str = None, subject: str = None, age: int = None):
        """Добавление нового пользователя с дополнительными полями включая возраст"""
        try:
            conn = await cls.get_connection()

            await conn.execute(
                "INSERT OR REPLACE INTO users (id, username, full_name, role, tutor_id, timezone, subject, age) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, username, full_name, role, tutor_id, timezone or 'MSK+0', subject, age)
            )
            await conn.commit()
            logger.info(f"✅ Пользователь {user_id} добавлен с ролью {role}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка добавления пользователя {user_id}: {e}")
            return False

    @classmethod
    async def get_user(cls, user_id: int):
        """Получение пользователя по ID"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            return await cursor.fetchone()
        except Exception as e:
            logger.error(f"❌ Ошибка получения пользователя {user_id}: {e}")
            return None

    @classmethod
    async def get_all_users(cls):
        """Получение всех пользователей"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("SELECT * FROM users ORDER BY created_at DESC")
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения всех пользователей: {e}")
            return []

    @classmethod
    async def get_payments_for_tutor(cls, tutor_id: int):
        """Получение платежей для репетитора"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT l.id, l.lesson_date, l.lesson_time, l.cost, l.payment_status,
                       u.full_name, u.username
                FROM lessons l
                JOIN users u ON l.student_id = u.id
                WHERE l.tutor_id = ?
                ORDER BY l.lesson_date DESC
            """, (tutor_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения платежей: {e}")
            return []

    @classmethod
    async def get_tutor_all_lessons(cls, tutor_id: int):
        """Получение всех уроков репетитора"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT l.*, u.full_name, u.username
                FROM lessons l
                JOIN users u ON l.student_id = u.id
                WHERE l.tutor_id = ?
                ORDER BY l.lesson_date DESC
            """, (tutor_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения всех уроков: {e}")
            return []

    @classmethod
    async def get_tutor_vacations(cls, tutor_id: int):
        """Получение отпусков репетитора"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT * FROM vacation_periods 
                WHERE tutor_id = ? AND is_active = TRUE
                ORDER BY start_date
            """, (tutor_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения отпусков: {e}")
            return []

    @classmethod
    async def get_group_lessons_for_tutor(cls, tutor_id: int):
        """Получение групповых уроков репетитора"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT g.id, g.name, g.description, COUNT(gm.student_id) as member_count
                FROM groups g
                LEFT JOIN group_members gm ON g.id = gm.group_id AND gm.is_active = TRUE
                WHERE g.tutor_id = ? AND g.is_active = TRUE
                GROUP BY g.id, g.name, g.description
                ORDER BY g.created_at DESC
            """, (tutor_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения групповых уроков: {e}")
            return []

    @classmethod
    async def get_notification_settings(cls, user_id: int):
        """Получение настроек уведомлений пользователя"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT * FROM notification_settings WHERE user_id = ?
            """, (user_id,))
            result = await cursor.fetchone()

            if not result:
                # Создаем настройки по умолчанию
                await cls.create_default_notification_settings(user_id)
                return (user_id, True, True, True)

            return result
        except Exception as e:
            logger.error(f"❌ Ошибка получения настроек уведомлений: {e}")
            return (user_id, True, True, True)

    @classmethod
    async def update_tutor_profile(cls, tutor_id: int, field: str, value):
        """Обновление поля профиля репетитора"""
        try:
            conn = await cls.get_connection()

            valid_fields = ['name', 'subjects', 'cost_per_hour', 'timezone', 'telegram_link']
            if field not in valid_fields:
                logger.error(f"❌ Недопустимое поле: {field}")
                return False

            if field == 'cost_per_hour':
                value = int(float(value))

            await conn.execute(f"""
                UPDATE tutors SET {field} = ? WHERE id = ?
            """, (value, tutor_id))
            await conn.commit()
            logger.info(f"✅ Обновлен профиль репетитора {tutor_id}: {field} = {value}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка обновления профиля: {e}")
            return False

    @classmethod
    async def add_lesson(cls, *, student_id, tutor_id, lesson_date, lesson_time, cost):
        conn = await cls.get_connection()
        cursor = await conn.execute("""
            INSERT INTO lessons (student_id, tutor_id, lesson_date, lesson_time, cost)
            SELECT student.id, tutor.id, ?, ?, ?
            FROM users student JOIN users tutor ON tutor.id = student.tutor_id
            WHERE student.id = ? AND student.role = 'student' AND tutor.id = ?
              AND tutor.role IN ('admin', 'superadmin') AND student.is_archived = 0
        """, (lesson_date, lesson_time, cost, student_id, tutor_id))
        await conn.commit()
        return cursor.rowcount == 1

    @classmethod
    async def add_free_slot(cls, tutor_id: int, slot_date: str, slot_time: str):
        """Добавление свободного слота"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""
                INSERT INTO available_slots (tutor_id, slot_date, slot_time)
                VALUES (?, ?, ?)
            """, (tutor_id, slot_date, slot_time))
            await conn.commit()
            logger.info(f"✅ Добавлен свободный слот: {slot_date} {slot_time}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка добавления слота: {e}")
            return False

    @classmethod
    async def get_tutor_upcoming_lessons(cls, tutor_id: int, limit: int = 10):
        """Получение ближайших уроков репетитора"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT l.id, l.student_id, l.tutor_id, l.lesson_date, l.lesson_time, 
                       l.status, l.payment_status, l.notes, l.cost,
                       u.full_name, u.username
                FROM lessons l
                JOIN users u ON l.student_id = u.id
                WHERE l.tutor_id = ? AND l.lesson_date >= date('now')
                ORDER BY l.lesson_date, l.lesson_time
                LIMIT ?
            """, (tutor_id, limit))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения ближайших уроков: {e}")
            return []

    @classmethod
    async def delete_student(cls, student_id: int):
        """Удаление ученика"""
        try:
            conn = await cls.get_connection()
            await conn.execute("DELETE FROM users WHERE id = ? AND role = 'student'", (student_id,))
            await conn.commit()
            logger.info(f"✅ Ученик {student_id} удален")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка удаления ученика: {e}")
            return False

    @classmethod
    async def add_message(cls, sender_id: int, recipient_id: int, content: str, message_type: str = "text",
                          file_id: str = None):
        """Добавление сообщения"""
        try:
            conn = await cls.get_connection()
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

    @classmethod
    async def get_messages_between_users(cls, user1_id: int, user2_id: int):
        """Получение сообщений между двумя пользователями"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT * FROM messages 
                WHERE (sender_id = ? AND recipient_id = ?) OR (sender_id = ? AND recipient_id = ?)
                ORDER BY sent_at ASC
            """, (user1_id, user2_id, user2_id, user1_id))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения сообщений: {e}")
            return []

    @classmethod
    async def get_recent_messages_for_user(cls, user_id: int):
        """Получение последних сообщений для пользователя"""
        try:
            conn = await cls.get_connection()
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

    @classmethod
    async def get_student_tutor(cls, student_id: int):
        """Получение репетитора студента"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute(
                """SELECT u.id, u.username, u.full_name, u.role FROM users u JOIN users s ON s.tutor_id = u.id WHERE s.id = ? AND s.role = 'student' ORDER BY u.full_name""",
                (student_id,))
            return await cursor.fetchone()
        except Exception as e:
            logger.error(f"❌ Ошибка получения репетитора студента: {e}")
            return None

    @classmethod
    async def add_homework(cls, tutor_id: int, student_id: int, content_type: str, content_data: str,
                           description: str = None):
        """Добавление домашнего задания"""
        try:
            conn = await cls.get_connection()
            await conn.execute(
                """INSERT INTO homework (tutor_id, student_id, content_type, content_data, description) VALUES (?, ?, ?, ?, ?)""",
                (tutor_id, student_id, content_type, content_data, description))
            await conn.commit()
            logger.info(f"✅ ДЗ добавлено от репетитора {tutor_id} для ученика {student_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка добавления ДЗ: {e}")
            return False

    @classmethod
    async def get_homework_for_student(cls, student_id: int):
        """Получение домашних заданий для студента"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""SELECT * FROM homework WHERE student_id = ? ORDER BY assigned_at DESC""",
                                        (student_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения ДЗ для студента: {e}")
            return []

    @classmethod
    async def get_homework_by_tutor(cls, tutor_id: int):
        """Получение всех ДЗ репетитора"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""SELECT * FROM homework WHERE tutor_id = ? ORDER BY assigned_at DESC""",
                                        (tutor_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения ДЗ репетитора: {e}")
            return []

    @classmethod
    async def get_student_upcoming_lessons(cls, student_id: int):
        """Получение предстоящих уроков студента"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute(
                """SELECT l.*, u.full_name as tutor_name, u.username as tutor_username FROM lessons l JOIN users u ON l.tutor_id = u.id WHERE l.student_id = ? AND l.lesson_date >= date('now') ORDER BY l.lesson_date, l.lesson_time""",
                (student_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения уроков студента: {e}")
            return []

    @classmethod
    async def get_tutor_students(cls, tutor_id: int, include_archived: bool = False):
        """Получение студентов репетитора"""
        try:
            conn = await cls.get_connection()
            if include_archived:
                cursor = await conn.execute(
                    """SELECT id, username, full_name, role FROM users WHERE tutor_id = ? AND role IN ('student', 'archived') ORDER BY full_name""",
                    (tutor_id,))
            else:
                cursor = await conn.execute(
                    """SELECT id, username, full_name, role FROM users WHERE tutor_id = ? AND role = 'student' ORDER BY full_name""",
                    (tutor_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения студентов: {e}")
            return []

    @classmethod
    async def get_all_tutors(cls):
        """Получение всех репетиторов"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute(
                """SELECT id, username, full_name, role FROM users WHERE role = 'admin' ORDER BY full_name""", ())
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения репетиторов: {e}")
            return []

    @classmethod
    async def get_all_lessons(cls):
        """Получение всех уроков"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("SELECT * FROM lessons ORDER BY lesson_date DESC")
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения всех уроков: {e}")
            return []

    @classmethod
    async def get_all_homework(cls):
        """Получение всех ДЗ"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("SELECT * FROM homework ORDER BY assigned_at DESC")
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения всех ДЗ: {e}")
            return []

    @classmethod
    async def get_all_messages(cls):
        """Получение всех сообщений"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("SELECT * FROM messages ORDER BY sent_at DESC")
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения всех сообщений: {e}")
            return []

    @classmethod
    async def add_student_request(cls, student_id: int, tutor_id: int):
        """Добавление заявки студента"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute(
                """INSERT INTO student_requests (student_id, tutor_id, status) VALUES (?, ?, 'pending')""",
                (student_id, tutor_id))
            await conn.commit()
            return cursor.lastrowid
        except Exception as e:
            logger.error(f"❌ Ошибка добавления заявки: {e}")
            return None

    @classmethod
    async def get_student_requests_for_tutor(cls, tutor_id: int):
        """Получение заявок для репетитора с полной информацией о студентах"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT sr.id, sr.student_id, sr.tutor_id, sr.status, sr.created_at,
                       u.full_name, u.age, u.timezone, u.subject
                FROM student_requests sr
                JOIN users u ON sr.student_id = u.id
                WHERE sr.tutor_id = ? AND sr.status = 'pending'
                ORDER BY sr.created_at DESC
            """, (tutor_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения заявок: {e}")
            return []

    @classmethod
    async def get_student_request_by_id(cls, request_id: int):
        """Получение заявки студента по ID"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT sr.id, sr.student_id, sr.tutor_id, sr.status, sr.created_at,
                       u.full_name, u.age, u.timezone, u.subject
                FROM student_requests sr
                JOIN users u ON sr.student_id = u.id
                WHERE sr.id = ?
            """, (request_id,))
            return await cursor.fetchone()
        except Exception as e:
            logger.error(f"❌ Ошибка получения заявки по ID: {e}")
            return None

    @classmethod
    async def get_conversation_history(cls, tutor_id: int, student_id: int):
        """Получение истории переписки между репетитором и студентом"""
        try:
            conn = await cls.get_connection()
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

    @classmethod
    async def get_student_schedule(cls, tutor_id: int, student_id: int):
        """Получение расписания студента"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT l.*, u.full_name as student_name
                FROM lessons l
                JOIN users u ON l.student_id = u.id
                WHERE l.tutor_id = ? AND l.student_id = ? 
                  AND l.lesson_date >= date('now')
                ORDER BY l.lesson_date, l.lesson_time
            """, (tutor_id, student_id))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения расписания студента: {e}")
            return []

    @classmethod
    async def get_standard_schedule(cls, tutor_id: int, student_id: int):
        """Получение стандартного расписания студента"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT * FROM standard_schedule 
                WHERE tutor_id = ? AND student_id = ? AND is_active = TRUE
                ORDER BY day_of_week, lesson_time
            """, (tutor_id, student_id))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения стандартного расписания: {e}")
            return []

    @classmethod
    async def get_homework_by_id(cls, homework_id: int):
        """Получение домашнего задания по ID"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT * FROM homework WHERE id = ?
            """, (homework_id,))
            return await cursor.fetchone()
        except Exception as e:
            logger.error(f"❌ Ошибка получения ДЗ по ID: {e}")
            return None

    @classmethod
    async def submit_homework(cls, student_id: int, tutor_id: int, content_type: str,
                              content_data: str, description: str = None, homework_id: int = None):
        """Сдача домашнего задания студентом"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""
                INSERT INTO homework_submissions 
                (student_id, tutor_id, homework_id, content_type, content_data, description)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (student_id, tutor_id, homework_id, content_type, content_data, description))
            await conn.commit()
            logger.info(f"✅ ДЗ сдано студентом {student_id} репетитору {tutor_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка сдачи ДЗ: {e}")
            return False

    @classmethod
    async def get_messages_for_user(cls, user_id: int):
        """Получение сообщений для пользователя"""
        try:
            conn = await cls.get_connection()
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

    @classmethod
    async def create_group(cls, tutor_id: int, name: str, description: str = None):
        """Создание новой группы"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                INSERT INTO groups (tutor_id, name, description)
                VALUES (?, ?, ?)
            """, (tutor_id, name, description))
            await conn.commit()
            logger.info(f"✅ Группа '{name}' создана репетитором {tutor_id}")
            return cursor.lastrowid
        except Exception as e:
            logger.error(f"❌ Ошибка создания группы: {e}")
            return None

    @classmethod
    async def add_student_to_group(cls, group_id: int, student_id: int):
        """Добавление студента в группу"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""
                INSERT OR REPLACE INTO group_members (group_id, student_id)
                VALUES (?, ?)
            """, (group_id, student_id))
            await conn.commit()
            logger.info(f"✅ Студент {student_id} добавлен в группу {group_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка добавления студента в группу: {e}")
            return False

    @classmethod
    async def get_group_members(cls, group_id: int):
        """Получение участников группы"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT u.id, u.username, u.full_name, gm.joined_at
                FROM group_members gm
                JOIN users u ON gm.student_id = u.id
                WHERE gm.group_id = ? AND gm.is_active = TRUE
                ORDER BY u.full_name
            """, (group_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения участников группы: {e}")
            return []

    @classmethod
    async def assign_homework_to_group(cls, tutor_id: int, group_id: int, content_type: str,
                                       content_data: str, description: str = None):
        """Назначение ДЗ всей группе"""
        try:
            conn = await cls.get_connection()

            # Получаем всех участников группы
            members = await cls.get_group_members(group_id)

            success_count = 0
            for member in members:
                student_id = member[0]
                success = await cls.add_homework(tutor_id, student_id, content_type, content_data, description)
                if success:
                    success_count += 1

            logger.info(f"✅ ДЗ назначено {success_count} студентам из группы {group_id}")
            return success_count > 0
        except Exception as e:
            logger.error(f"❌ Ошибка назначения ДЗ группе: {e}")
            return False

    @classmethod
    async def schedule_group_lesson(cls, tutor_id: int, group_id: int, lesson_date: str,
                                    lesson_time: str, duration: int = 60):
        """Планирование группового урока"""
        try:
            conn = await cls.get_connection()

            # Получаем всех участников группы
            members = await cls.get_group_members(group_id)

            success_count = 0
            for member in members:
                student_id = member[0]
                await conn.execute("""
                    INSERT INTO lessons (student_id, tutor_id, lesson_date, lesson_time, duration, status)
                    VALUES (?, ?, ?, ?, ?, 'scheduled')
                """, (student_id, tutor_id, lesson_date, lesson_time, duration))
                success_count += 1

            await conn.commit()
            logger.info(f"✅ Групповой урок запланирован для {success_count} студентов")
            return success_count > 0
        except Exception as e:
            logger.error(f"❌ Ошибка планирования группового урока: {e}")
            return False

    @classmethod
    async def approve_student_request(cls, request_id: int, tutor_id: int):
        """Принятие заявки студента"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""
                UPDATE student_requests SET status = 'approved', processed_at = CURRENT_TIMESTAMP 
                WHERE id = ? AND tutor_id = ?
            """, (request_id, tutor_id))
            await conn.commit()
            logger.info(f"✅ Заявка {request_id} принята репетитором {tutor_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка принятия заявки: {e}")
            return False

    @classmethod
    async def reject_student_request(cls, request_id: int):
        """Отклонение заявки студента"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""
                UPDATE student_requests SET status = 'rejected', processed_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            """, (request_id,))
            await conn.commit()
            logger.info(f"✅ Заявка {request_id} отклонена")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка отклонения заявки: {e}")
            return False

    @classmethod
    async def get_tutor(cls, tutor_id: int):
        """Получение информации о репетиторе"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("SELECT * FROM tutors WHERE id = ?", (tutor_id,))
            result = await cursor.fetchone()

            if not result:
                # Если записи в tutors нет, создаем на основе users
                user = await cls.get_user(tutor_id)
                if user and user[3] in ['admin', 'superadmin']:
                    await conn.execute(
                        """INSERT INTO tutors (id, name, username, subjects, cost_per_hour, timezone) VALUES (?, ?, ?, ?, ?, ?)""",
                        (tutor_id, user[2], user[1], "", 1000, "MSK+0"))
                    await conn.commit()
                    cursor = await conn.execute("SELECT * FROM tutors WHERE id = ?", (tutor_id,))
                    result = await cursor.fetchone()

            return result
        except Exception as e:
            logger.error(f"❌ Ошибка получения репетитора: {e}")
            return None

    @classmethod
    async def update_tutor_cost(cls, tutor_id: int, cost: int):
        """Обновление стоимости репетитора"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""UPDATE tutors SET cost_per_hour = ? WHERE id = ?""", (cost, tutor_id))
            await conn.commit()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка обновления стоимости: {e}")
            return False

    @classmethod
    async def update_tutor_timezone(cls, tutor_id: int, timezone: str):
        """Обновление часового пояса репетитора"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""UPDATE tutors SET timezone = ? WHERE id = ?""", (timezone, tutor_id))
            await conn.commit()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка обновления часового пояса: {e}")
            return False

    @classmethod
    async def update_tutor_profile(cls, tutor_id: int, profile: TutorProfile):
        """Обновление профиля репетитора"""
        try:
            conn = await cls.get_connection()
            await conn.execute(
                """UPDATE tutors SET name = ?, username = ?, subjects = ?, cost_per_hour = ?, telegram_link = ? WHERE id = ?""",
                (profile.name, profile.username, profile.subjects, profile.cost, profile.link, tutor_id))
            await conn.commit()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка обновления профиля: {e}")
            return False

    @classmethod
    async def add_tutor_with_username(cls, tutor_id: int, profile: TutorProfile):
        """Добавление профиля с часовым поясом пользователя."""
        try:
            conn = await cls.get_connection()
            user = await cls.get_user(tutor_id)
            username = profile.username or (user["username"] if user else None)
            timezone = (user["timezone"] if user else None) or "MSK+0"

            await conn.execute(
                """INSERT OR REPLACE INTO tutors (id, name, username, subjects, cost_per_hour, timezone, telegram_link) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (tutor_id, profile.name, username, profile.subjects, profile.cost, timezone, profile.link))
            await conn.commit()
            logger.info(f"✅ Профиль репетитора {tutor_id} создан")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка создания профиля репетитора {tutor_id}: {e}")
            return False

    @classmethod
    async def create_default_notification_settings(cls, user_id: int):
        """Создание настроек уведомлений по умолчанию"""
        try:
            conn = await cls.get_connection()
            await conn.execute(
                """INSERT OR REPLACE INTO notification_settings (user_id, lesson_reminder, payment_reminder, homework_reminder) VALUES (?, TRUE, TRUE, TRUE)""",
                (user_id,))
            await conn.commit()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка создания настроек уведомлений: {e}")
            return False

    @classmethod
    async def update_user_role(cls, user_id: int, new_role: str):
        """Обновление роли пользователя"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""UPDATE users SET role = ? WHERE id = ?""", (new_role, user_id))
            await conn.commit()
            logger.info(f"✅ Роль пользователя {user_id} изменена на {new_role}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка обновления роли пользователя {user_id}: {e}")
            return False

    @classmethod
    async def create_tutor_profile(cls, tutor_id: int, name: str, subjects: str, cost: int, timezone: str,
                                   lesson_link: str):
        """Создание профиля репетитора"""
        try:
            conn = await cls.get_connection()

            # Получаем username пользователя
            user = await cls.get_user(tutor_id)
            username = user[1] if user else None

            await conn.execute(
                """INSERT OR REPLACE INTO tutors (id, name, username, subjects, cost_per_hour, timezone, telegram_link) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (tutor_id, profile.name, username, profile.subjects, profile.cost, timezone, profile.link))
            await conn.commit()
            logger.info(f"✅ Профиль репетитора {tutor_id} создан")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка создания профиля репетитора {tutor_id}: {e}")
            return False

    @classmethod
    async def get_lessons_due_for_payment_reminder(cls, tutor_id: int, current_datetime):
        """Получение уроков, требующих напоминания об оплате"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute(
                """SELECT l.*, u.full_name, u.username FROM lessons l JOIN users u ON l.student_id = u.id WHERE l.tutor_id = ? AND l.payment_status = 'pending' AND datetime(l.lesson_date || ' ' || l.lesson_time) <= datetime(?) ORDER BY l.lesson_date, l.lesson_time""",
                (tutor_id, current_datetime.strftime('%Y-%m-%d %H:%M')))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения уроков для напоминания об оплате: {e}")
            return []

    @classmethod
    async def get_tutor_students_and_groups(cls, tutor_id: int):
        """Получение студентов и групп репетитора для управления расписанием"""
        try:
            conn = await cls.get_connection()

            # Получаем студентов
            cursor = await conn.execute("""
                SELECT id, username, full_name, role, 'student' as item_type
                FROM users 
                WHERE tutor_id = ? AND role = 'student'
                ORDER BY full_name
            """, (tutor_id,))
            students = await cursor.fetchall()

            # Получаем группы
            cursor = await conn.execute("""
                SELECT ('group_' || id) as id, '' as username, name as full_name, 'group' as role, 'group' as item_type
                FROM groups 
                WHERE tutor_id = ? AND is_active = TRUE
                ORDER BY name
            """, (tutor_id,))
            groups = await cursor.fetchall()

            # Исправлена конкатенация для SQLite и улучшена обработка результатов
            result = []

            # Добавляем студентов
            for student in students:
                result.append(student)

            # Добавляем группы
            for group in groups:
                result.append(group)

            logger.info(f"✅ Получено {len(students)} студентов и {len(groups)} групп для репетитора {tutor_id}")
            return result

        except Exception as e:
            logger.error(f"❌ Ошибка получения студентов и групп: {e}")
            return []

    @classmethod
    async def get_tutor_groups(cls, tutor_id: int):
        """Получение групп репетитора"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT g.id, g.name, g.description, COUNT(gm.student_id) as member_count
                FROM groups g
                LEFT JOIN group_members gm ON g.id = gm.group_id AND gm.is_active = TRUE
                WHERE g.tutor_id = ? AND g.is_active = TRUE
                GROUP BY g.id, g.name, g.description
                ORDER BY g.created_at DESC
            """, (tutor_id,))
            return await cursor.fetchall()
        except Exception as e:
            logger.error(f"❌ Ошибка получения групп репетитора: {e}")
            return []

    @classmethod
    async def get_pending_applications(cls, tutor_id: int):
        """Получение заявок студентов для репетитора с полной информацией"""
        return await cls.get_student_requests_for_tutor(tutor_id)

    @classmethod
    async def update_student_request_status(cls, request_id: int, status: str):
        """Обновление статуса заявки студента"""
        try:
            conn = await cls.get_connection()
            await conn.execute("""
                UPDATE student_requests SET status = ?, processed_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            """, (status, request_id))
            await conn.commit()
            logger.info(f"✅ Статус заявки {request_id} обновлен на {status}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка обновления статуса заявки: {e}")
            return False

    @classmethod
    async def get_student_request(cls, request_id: int):
        """Получение заявки по ID"""
        try:
            conn = await cls.get_connection()
            cursor = await conn.execute("""
                SELECT sr.id, sr.student_id, sr.tutor_id, sr.status, sr.created_at,
                       u.full_name, u.age, u.timezone, u.subject
                FROM student_requests sr
                JOIN users u ON sr.student_id = u.id
                WHERE sr.id = ?
            """, (request_id,))
            return await cursor.fetchone()
        except Exception as e:
            logger.error(f"❌ Ошибка получения заявки: {e}")
            return None
