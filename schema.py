"""Создание таблиц и обновление прежних схем SQLite."""
import logging

logger = logging.getLogger(__name__)


async def initialize_schema(conn):
    await create_users(conn)
    await create_tutors(conn)
    await create_lessons(conn)
    await create_homework(conn)
    await upgrade_homework(conn)
    await create_submissions(conn)
    await create_messages(conn)
    await upgrade_messages(conn)
    await create_requests(conn)
    await create_slots(conn)
    await create_vacations(conn)
    await create_groups(conn)
    await create_members(conn)
    await create_schedule(conn)
    await create_settings(conn)
    await upgrade_users(conn)


async def create_users(conn):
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


async def create_tutors(conn):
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


async def create_lessons(conn):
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


async def create_homework(conn):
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


async def upgrade_homework(conn):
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


async def create_submissions(conn):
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


async def create_messages(conn):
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


async def upgrade_messages(conn):
    cursor = await conn.execute("PRAGMA table_info(messages)")
    columns = await cursor.fetchall()
    column_names = [col[1] for col in columns]

    if 'file_id' not in column_names:
        logger.info("Добавляем недостающую колонку file_id в таблицу messages")
        await conn.execute("ALTER TABLE messages ADD COLUMN file_id TEXT")


async def create_requests(conn):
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


async def create_slots(conn):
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


async def create_vacations(conn):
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


async def create_groups(conn):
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


async def create_members(conn):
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


async def create_schedule(conn):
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


async def create_settings(conn):
    await conn.execute('''
        CREATE TABLE IF NOT EXISTS notification_settings (
            user_id INTEGER PRIMARY KEY,
            lesson_reminder BOOLEAN DEFAULT TRUE,
            payment_reminder BOOLEAN DEFAULT TRUE,
            homework_reminder BOOLEAN DEFAULT TRUE,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')


async def upgrade_users(conn):
    cursor = await conn.execute("PRAGMA table_info(users)")
    columns = await cursor.fetchall()
    column_names = [col[1] for col in columns]

    if 'age' not in column_names:
        logger.info("Добавляем недостающую колонку age в таблицу users")
        await conn.execute("ALTER TABLE users ADD COLUMN age INTEGER")
