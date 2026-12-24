"""Данные для периодических задач. Даты в БД хранятся без часового пояса."""
from datetime import timedelta

from database import Database


async def daily_lessons(user_id, day, *, for_tutor):
    conn = await Database.get_connection()
    owner, other = ("tutor_id", "student_id") if for_tutor else ("student_id", "tutor_id")
    return await conn.execute_fetchall(f"""
        SELECT l.lesson_time, u.full_name
        FROM lessons l JOIN users u ON u.id = l.{other}
        LEFT JOIN notification_settings n ON n.user_id = l.{owner}
        WHERE l.{owner} = ? AND l.lesson_date = ? AND l.status = 'scheduled'
          AND COALESCE(n.lesson_reminder, 1) = 1 AND u.is_archived = 0
        ORDER BY l.lesson_time
    """, (user_id, day))


async def upcoming_lessons(now):
    # Задача запускается каждые 30 минут. Окна соседних запусков не пересекаются.
    conn = await Database.get_connection()
    return await conn.execute_fetchall("""
        SELECT l.student_id, l.tutor_id, l.lesson_time,
               COALESCE(s.lesson_reminder, 1), COALESCE(t.lesson_reminder, 1)
        FROM lessons l
        JOIN users u ON u.id = l.student_id AND u.is_archived = 0
        LEFT JOIN notification_settings s ON s.user_id = l.student_id
        LEFT JOIN notification_settings t ON t.user_id = l.tutor_id
        WHERE l.status = 'scheduled'
          AND datetime(l.lesson_date || ' ' || l.lesson_time) > datetime(?)
          AND datetime(l.lesson_date || ' ' || l.lesson_time) <= datetime(?)
    """, (now + timedelta(minutes=30), now + timedelta(hours=1)))


async def due_homework(now):
    conn = await Database.get_connection()
    return await conn.execute_fetchall("""
        SELECT h.student_id, COALESCE(NULLIF(h.description, ''), 'Откройте раздел домашних заданий')
        FROM homework h JOIN users u ON u.id = h.student_id
        LEFT JOIN notification_settings n ON n.user_id = h.student_id
        WHERE h.is_completed = 0 AND u.is_archived = 0 AND COALESCE(n.homework_reminder, 1) = 1
          AND datetime(h.reminder_date || ' ' || h.reminder_time) > datetime(?)
          AND datetime(h.reminder_date || ' ' || h.reminder_time) <= datetime(?)
    """, (now - timedelta(hours=1), now))
