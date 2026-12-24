import student_menu
from tutor_profile import TutorProfile
import logging
from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from database import Database
from keyboards import (
    get_main_menu_keyboard, get_admin_menu_keyboard, get_students_keyboard,
    get_student_actions_keyboard, get_homework_keyboard, get_cancel_button,
    get_confirmation_keyboard, get_weekdays_keyboard, get_time_slots_keyboard,
    get_student_schedule_keyboard, get_homework_submissions_keyboard,
    get_vacation_keyboard, get_group_lessons_keyboard, get_homework_content_keyboard,
    get_reminder_dates_keyboard, get_student_requests_keyboard, get_request_decision_keyboard,
    get_message_type_keyboard, get_vacation_actions_keyboard, get_free_slots_keyboard,
    get_archived_students_keyboard, get_archive_actions_keyboard, get_student_homework_content_keyboard,
    get_reminder_options_keyboard, get_available_slots_keyboard, get_new_lesson_date_keyboard
)
from states import (
    AdminStates, HomeworkStates, ScheduleStates, MessageStates,
    GroupLessonStates, RescheduleStates, CancelLessonStates
)
from constants import ROLES, CONTENT_TYPES, has_role
from notifications import notification_service

logger = logging.getLogger(__name__)
router = Router()


# Проверка прав администратора
async def check_admin_rights(user_id: int) -> bool:
    """Проверка прав администратора"""
    user = await Database.get_user(user_id)
    if not user:
        return False

    # Проверяем роль в БД или специальные права
    return user[3] in [ROLES["ADMIN"], ROLES["SUPERADMIN"]] or has_role(user_id, ROLES["ADMIN"])


# ИСПРАВЛЕНО: Все кнопки главного меню админа
@router.message(F.text == "⚙️ Настроить профиль")
async def setup_profile_menu(message: Message, state: FSMContext):
    """Настройка профиля репетитора"""
    try:
        if not await check_admin_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав репетитора.")
            return

        await state.clear()
        tutor_info = await Database.get_tutor(message.from_user.id)

        if tutor_info:
            profile_text = f"""⚙️ <b>Настройка профиля репетитора</b>

👨‍🏫 <b>Текущие данные:</b>
• Имя: {tutor_info[1] or 'не указано'}
• Username: @{tutor_info[2] or 'не указан'}
• Предметы: {tutor_info[3] or 'не указаны'}
• Стоимость: {tutor_info[4] or 0} руб/урок
• Ссылка на урок: {tutor_info[5] or 'не указана'}

📝 Введите новое имя или нажмите "Пропустить":"""
        else:
            profile_text = """⚙️ <b>Настройка профиля репетитора</b>

📝 Введите ваше имя:"""

        await message.answer(profile_text, reply_markup=get_cancel_button())
        await state.set_state(AdminStates.waiting_for_profile_name)

    except Exception as e:
        logger.error(f"❌ Ошибка в setup_profile_menu: {e}")
        await message.answer("❌ Произошла ошибка при открытии настроек профиля.")


@router.message(AdminStates.waiting_for_profile_name)
async def process_profile_name(message: Message, state: FSMContext):
    """Обработка имени репетитора"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Настройка профиля отменена.", reply_markup=get_admin_menu_keyboard())
            return

        name = message.text if message.text != "Пропустить" else None
        await state.update_data(name=name)

        await message.answer(
            "📱 <b>Username в Telegram</b>\n\n"
            "Введите ваш username (без @) или нажмите 'Пропустить':\n\n"
            "💡 <i>Это нужно для кнопки 'Связаться в Telegram'</i>",
            reply_markup=get_cancel_button()
        )
        await state.set_state(AdminStates.waiting_for_profile_username)

    except Exception as e:
        logger.error(f"❌ Ошибка в process_profile_name: {e}")
        await message.answer("❌ Произошла ошибка.")


@router.message(AdminStates.waiting_for_profile_username)
async def process_profile_username(message: Message, state: FSMContext):
    """Обработка username репетитора"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Настройка профиля отменена.", reply_markup=get_admin_menu_keyboard())
            return

        username = message.text.replace("@", "") if message.text != "Пропустить" else None
        await state.update_data(username=username)

        await message.answer(
            "📚 <b>Предметы</b>\n\n"
            "Введите предметы через запятую или нажмите 'Пропустить':\n\n"
            "💡 <i>Например: Математика, Физика, Химия</i>",
            reply_markup=get_cancel_button()
        )
        await state.set_state(AdminStates.waiting_for_profile_subjects)

    except Exception as e:
        logger.error(f"❌ Ошибка в process_profile_username: {e}")
        await message.answer("❌ Произошла ошибка.")


@router.message(AdminStates.waiting_for_profile_subjects)
async def process_profile_subjects(message: Message, state: FSMContext):
    """Обработка предметов репетитора"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Настройка профиля отменена.", reply_markup=get_admin_menu_keyboard())
            return

        subjects = message.text if message.text != "Пропустить" else None
        await state.update_data(subjects=subjects)

        await message.answer(
            "💰 <b>Стоимость урока</b>\n\n"
            "Введите стоимость в рублях или нажмите 'Пропустить':\n\n"
            "💡 <i>Например: 1500</i>",
            reply_markup=get_cancel_button()
        )
        await state.set_state(AdminStates.waiting_for_profile_cost)

    except Exception as e:
        logger.error(f"❌ Ошибка в process_profile_subjects: {e}")
        await message.answer("❌ Произошла ошибка.")


@router.message(AdminStates.waiting_for_profile_cost)
async def process_profile_cost(message: Message, state: FSMContext):
    """Обработка стоимости урока"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Настройка профиля отменена.", reply_markup=get_admin_menu_keyboard())
            return

        cost = None
        if message.text != "Пропустить":
            try:
                cost = float(message.text)
                if cost < 0:
                    await message.answer("❌ Стоимость не может быть отрицательной.")
                    return
            except ValueError:
                await message.answer("❌ Неверный формат стоимости. Введите число:")
                return

        await state.update_data(cost=cost)

        await message.answer(
            "🔗 <b>Ссылка на урок</b>\n\n"
            "Введите ссылку (Zoom, Meet и т.д.) или нажмите 'Пропустить':\n\n"
            "💡 <i>Например: https://example.org/lesson</i>",
            reply_markup=get_cancel_button()
        )
        await state.set_state(AdminStates.waiting_for_profile_link)

    except Exception as e:
        logger.error(f"❌ Ошибка в process_profile_cost: {e}")
        await message.answer("❌ Произошла ошибка.")


@router.message(AdminStates.waiting_for_profile_link)
async def process_profile_link(message: Message, state: FSMContext):
    """Обработка ссылки на урок"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Настройка профиля отменена.", reply_markup=get_admin_menu_keyboard())
            return

        link = message.text if message.text != "Пропустить" else None
        data = await state.get_data()

        # Получаем текущие данные
        current_tutor = await Database.get_tutor(message.from_user.id)

        # Обновляем только те поля, которые были изменены
        name = data.get('name') or (current_tutor[1] if current_tutor else "Репетитор")
        username = data.get('username') or (current_tutor[2] if current_tutor else None)
        subjects = data.get('subjects') or (current_tutor[3] if current_tutor else "Не указано")
        cost = data.get('cost') or (current_tutor[4] if current_tutor else 1000)
        final_link = link or (current_tutor[5] if current_tutor else None)

        # Обновляем профиль
        profile = TutorProfile(name=name, username=username, subjects=subjects,
                               cost=cost, link=final_link)
        success = await Database.update_tutor_profile(message.from_user.id, profile)

        if success:
            await message.answer(
                f"✅ <b>Профиль обновлен!</b>\n\n"
                f"👨‍🏫 <b>Имя:</b> {name}\n"
                f"📱 <b>Username:</b> @{username or 'не указан'}\n"
                f"📚 <b>Предметы:</b> {subjects}\n"
                f"💰 <b>Стоимость:</b> {cost} руб/урок\n"
                f"🔗 <b>Ссылка:</b> {final_link or 'не указана'}",
                reply_markup=get_admin_menu_keyboard()
            )
        else:
            await message.answer(
                "❌ Произошла ошибка при обновлении профиля.",
                reply_markup=get_admin_menu_keyboard()
            )

        await state.clear()

    except Exception as e:
        logger.error(f"❌ Ошибка в process_profile_link: {e}")
        await message.answer("❌ Произошла ошибка при обновлении профиля.")


# ИСПРАВЛЕНО: УПРАВЛЕНИЕ РАСПИСАНИЕМ
@router.message(F.text == "📊 Управление расписанием")
async def schedule_management_menu(message: Message, state: FSMContext):
    """Меню управления расписанием"""
    try:
        if not await check_admin_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав репетитора.")
            return

        await state.clear()

        schedule_text = """📊 <b>Управление расписанием</b>

🔧 <b>Доступные действия:</b>
• ➕ Добавить урок для ученика
• 📅 Настроить стандартное расписание
• 🔄 Перенести урок
• ❌ Отменить урок
• 📅 Просмотреть расписание
• 🕐 Управление свободными окнами

💡 <b>Выберите ученика или группу для работы с расписанием:</b>"""

        # ИСПРАВЛЕНО: Получаем учеников И группы
        students_and_groups = await Database.get_tutor_students_and_groups(message.from_user.id)
        if not students_and_groups:
            await message.answer(
                "👥 <b>У вас пока нет учеников и групп.</b>\n\n"
                "Сначала примите заявки учеников в разделе 'Заявки учеников' или создайте группы.",
                reply_markup=get_admin_menu_keyboard()
            )
            return

        # Создаем клавиатуру с учениками и группами
        builder = InlineKeyboardBuilder()
        for item in students_and_groups:
            item_id, username, full_name, role, item_type = item
            if item_type == "group":
                # Для группы
                builder.add(InlineKeyboardButton(
                    text=f"👥 {full_name}",
                    callback_data=f"schedule_group_{item_id.replace('group_', '')}"
                ))
            else:
                # Для ученика
                name = full_name or username or f"Ученик {item_id}"
                builder.add(InlineKeyboardButton(
                    text=f"👤 {name}",
                    callback_data=f"schedule_student_{item_id}"
                ))
        builder.adjust(1)

        await message.answer(schedule_text, reply_markup=builder.as_markup())

    except Exception as e:
        logger.error(f"❌ Ошибка в schedule_management_menu: {e}")
        await message.answer("❌ Произошла ошибка при открытии управления расписанием.")


@router.callback_query(F.data.startswith("schedule_student_"))
async def handle_student_schedule(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора ученика для расписания"""
    try:
        student_id = int(callback.data.split("_")[2])

        # Получаем информацию об ученике
        student = await Database.get_user(student_id)
        if not student:
            await callback.message.edit_text("❌ Ученик не найден.")
            await callback.answer()
            return

        student_name = student[2] or student[1] or f"Ученик {student_id}"

        # Получаем расписание ученика
        schedule = await Database.get_student_schedule(callback.from_user.id, student_id)

        # Получаем стандартное расписание
        standard_schedule = await Database.get_standard_schedule(callback.from_user.id, student_id)

        schedule_text = f"📅 <b>Расписание ученика {student_name}</b>\n\n"

        # Показываем стандартное расписание
        if standard_schedule:
            schedule_text += f"📋 <b>Стандартное расписание:</b>\n"
            days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
            for std_schedule in standard_schedule:
                day_of_week = std_schedule[3]  # day_of_week
                lesson_time = std_schedule[4]  # lesson_time
                schedule_text += f"• {days[day_of_week]} в {lesson_time}\n"
            schedule_text += "\n"

        if schedule:
            schedule_text += f"📋 <b>Запланированные уроки ({len(schedule)}):</b>\n"
            for lesson in schedule[:10]:  # Показываем первые 10
                lesson_date = lesson[3]
                lesson_time = lesson[4]
                status = lesson[6]
                status_emoji = "✅" if status == "completed" else "📅" if status == "scheduled" else "❌"

                try:
                    date_obj = datetime.strptime(lesson_date, "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%d.%m.%Y")
                    day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date_obj.weekday()]
                    schedule_text += f"{status_emoji} {formatted_date} ({day_name}) в {lesson_time}\n"
                except:
                    schedule_text += f"{status_emoji} {lesson_date} в {lesson_time}\n"

            if len(schedule) > 10:
                schedule_text += f"... и еще {len(schedule) - 10} уроков\n"
        else:
            schedule_text += "📭 <b>Запланированных уроков нет</b>\n"

        schedule_text += "\n🔧 <b>Действия:</b>"

        # Создаем клавиатуру с действиями
        builder = InlineKeyboardBuilder()
        builder.add(
            InlineKeyboardButton(text="📅 Добавить урок", callback_data=f"add_lesson_{student_id}"),
            InlineKeyboardButton(text="📋 Стандартное расписание", callback_data=f"standard_schedule_{student_id}"),
            InlineKeyboardButton(text="🔄 Перенести урок", callback_data=f"reschedule_lessons_{student_id}"),
            InlineKeyboardButton(text="❌ Отменить урок", callback_data=f"cancel_lessons_{student_id}"),
            InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_schedule")
        )
        builder.adjust(2, 2, 1)

        await callback.message.edit_text(schedule_text, reply_markup=builder.as_markup())
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в handle_student_schedule: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


# ДОБАВЛЕНО: Стандартное расписание
@router.callback_query(F.data.startswith("standard_schedule_"))
async def handle_standard_schedule(callback: CallbackQuery, state: FSMContext):
    """Управление стандартным расписанием"""
    try:
        student_id = int(callback.data.split("_")[2])
        await state.update_data(student_id=student_id)

        student = await Database.get_user(student_id)
        student_name = student[2] if student else f"Ученик {student_id}"

        # Получаем текущее стандартное расписание
        standard_schedule = await Database.get_standard_schedule(callback.from_user.id, student_id)

        schedule_text = f"📋 <b>Стандартное расписание для {student_name}</b>\n\n"

        if standard_schedule:
            schedule_text += f"📅 <b>Текущее расписание:</b>\n"
            days = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
            for std_schedule in standard_schedule:
                day_of_week = std_schedule[3]  # day_of_week
                lesson_time = std_schedule[4]  # lesson_time
                schedule_text += f"• {days[day_of_week]} в {lesson_time}\n"
            schedule_text += "\n"
        else:
            schedule_text += "📭 <b>Стандартное расписание не настроено</b>\n\n"

        schedule_text += """💡 <b>Стандартное расписание</b> - это регулярные уроки по дням недели.
Например: каждую среду в 15:00.

🔧 <b>Действия:</b>"""

        builder = InlineKeyboardBuilder()
        builder.add(
            InlineKeyboardButton(text="➕ Добавить день", callback_data=f"add_standard_day_{student_id}"),
            InlineKeyboardButton(text="🔄 Генерировать уроки", callback_data=f"generate_lessons_{student_id}"),
            InlineKeyboardButton(text="🔙 К расписанию", callback_data=f"schedule_student_{student_id}")
        )
        builder.adjust(2, 1)

        await callback.message.edit_text(schedule_text, reply_markup=builder.as_markup())
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в handle_standard_schedule: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(F.data.startswith("add_standard_day_"))
async def add_standard_day(callback: CallbackQuery, state: FSMContext):
    """Добавление дня в стандартное расписание"""
    try:
        student_id = int(callback.data.split("_")[3])
        await state.update_data(student_id=student_id)

        await callback.message.edit_text(
            "📅 <b>Выберите день недели:</b>",
            reply_markup=get_weekdays_keyboard()
        )
        await state.set_state(ScheduleStates.waiting_for_day)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в add_standard_day: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(ScheduleStates.waiting_for_day, F.data.startswith("day_"))
async def process_standard_day(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора дня недели"""
    try:
        day_of_week = int(callback.data.split("_")[1]) - 1  # Преобразуем в 0-6
        await state.update_data(day_of_week=day_of_week)

        days = ["понедельник", "вторник", "среду", "четверг", "пятницу", "субботу", "воскресенье"]

        await callback.message.edit_text(
            f"🕐 <b>Выберите время для {days[day_of_week]}:</b>",
            reply_markup=get_time_slots_keyboard()
        )
        await state.set_state(ScheduleStates.waiting_for_time)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в process_standard_day: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(ScheduleStates.waiting_for_time, F.data.startswith("time_"))
async def process_standard_time(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора времени"""
    try:
        lesson_time = callback.data.split("_")[1]
        data = await state.get_data()
        student_id = data['student_id']
        day_of_week = data['day_of_week']

        # Добавляем в стандартное расписание
        success = await Database.add_standard_schedule(
            tutor_id=callback.from_user.id,
            student_id=student_id,
            day_of_week=day_of_week,
            lesson_time=lesson_time
        )

        if success:
            days = ["понедельник", "вторник", "среду", "четверг", "пятницу", "субботу", "воскресенье"]
            await callback.message.edit_text(
                f"✅ <b>Добавлено в стандартное расписание!</b>\n\n"
                f"📅 <b>День:</b> {days[day_of_week]}\n"
                f"🕐 <b>Время:</b> {lesson_time}\n\n"
                f"💡 Теперь можете сгенерировать уроки на основе этого расписания."
            )
        else:
            await callback.message.edit_text("❌ Произошла ошибка при добавлении в расписание.")

        await state.clear()
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в process_standard_time: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(F.data.startswith("generate_lessons_"))
async def generate_lessons_from_standard(callback: CallbackQuery, state: FSMContext):
    """Генерация уроков из стандартного расписания"""
    try:
        student_id = int(callback.data.split("_")[2])

        # Генерируем уроки на 4 недели вперед
        success = await Database.generate_lessons_from_standard_schedule(
            tutor_id=callback.from_user.id,
            student_id=student_id,
            weeks_ahead=4
        )

        if success:
            await callback.message.edit_text(
                f"✅ <b>Уроки сгенерированы!</b>\n\n"
                f"📅 Создано расписание на 4 недели вперед на основе стандартного расписания.\n\n"
                f"💡 Теперь вы можете переносить или отменять конкретные уроки по датам."
            )
        else:
            await callback.message.edit_text(
                "❌ Не удалось сгенерировать уроки.\n"
                "Возможно, стандартное расписание не настроено или уроки уже существуют."
            )

        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в generate_lessons_from_standard: {e}")
        await callback.message.edit_text("❌ Произошла ошибка при генерации уроков.")
        await callback.answer()


@router.callback_query(F.data.startswith("schedule_group_"))
async def handle_group_schedule(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора группы для расписания"""
    try:
        group_id = int(callback.data.split("_")[2])

        # Получаем информацию о группе
        group = await Database.get_group_by_id(group_id)
        if not group:
            await callback.message.edit_text("❌ Группа не найдена.")
            await callback.answer()
            return

        group_name = group[2]  # name

        # Получаем расписание группы
        schedule = await Database.get_group_schedule(callback.from_user.id, group_id)

        schedule_text = f"📅 <b>Расписание группы {group_name}</b>\n\n"

        if schedule:
            # ИСПРАВЛЕНО: Убираем дубликаты уроков
            unique_lessons = {}
            for lesson in schedule:
                lesson_date = lesson[3]
                lesson_time = lesson[4]
                lesson_key = f"{lesson_date}_{lesson_time}"
                if lesson_key not in unique_lessons:
                    unique_lessons[lesson_key] = lesson

            schedule_text += f"📋 <b>Уроки ({len(unique_lessons)}):</b>\n"
            for lesson in unique_lessons.values():
                lesson_date = lesson[3]
                lesson_time = lesson[4]
                status = lesson[6]
                status_emoji = "✅" if status == "completed" else "📅" if status == "scheduled" else "❌"

                try:
                    date_obj = datetime.strptime(lesson_date, "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%d.%m.%Y")
                    day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date_obj.weekday()]
                    schedule_text += f"{status_emoji} {formatted_date} ({day_name}) в {lesson_time}\n"
                except:
                    schedule_text += f"{status_emoji} {lesson_date} в {lesson_time}\n"
        else:
            schedule_text += "📭 <b>Расписание пусто</b>\n"

        schedule_text += "\n🔧 <b>Действия:</b>"

        # Создаем клавиатуру с действиями для группы
        builder = InlineKeyboardBuilder()
        builder.add(
            InlineKeyboardButton(text="📅 Добавить урок", callback_data=f"add_group_lesson_{group_id}"),
            InlineKeyboardButton(text="🔄 Перенести урок", callback_data=f"reschedule_group_lessons_{group_id}"),
            InlineKeyboardButton(text="❌ Отменить урок", callback_data=f"cancel_group_lessons_{group_id}"),
            InlineKeyboardButton(text="👥 Участники", callback_data=f"group_members_{group_id}"),
            InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_schedule")
        )
        builder.adjust(2, 2, 1)

        await callback.message.edit_text(schedule_text, reply_markup=builder.as_markup())
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в handle_group_schedule: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


# ИСПРАВЛЕНО: Добавление урока
@router.callback_query(F.data.startswith("add_lesson_"))
async def add_lesson_start(callback: CallbackQuery, state: FSMContext):
    """Начало добавления урока"""
    try:
        student_id = int(callback.data.split("_")[2])
        await state.update_data(student_id=student_id)

        student = await Database.get_user(student_id)
        student_name = student[2] if student else f"Ученик {student_id}"

        await callback.message.edit_text(
            f"📅 <b>Добавление урока для {student_name}</b>\n\n"
            f"Введите дату и время урока в формате:\n"
            f"<b>ДД.ММ.ГГГГ ЧЧ:ММ</b>\n\n"
            f"💡 <i>Например: 20.08.2025 15:00</i>"
        )
        await state.set_state(ScheduleStates.waiting_for_lesson_datetime)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в add_lesson_start: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.message(ScheduleStates.waiting_for_lesson_datetime)
async def process_lesson_datetime(message: Message, state: FSMContext):
    """Обработка даты и времени урока"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Добавление урока отменено.", reply_markup=get_admin_menu_keyboard())
            return

        try:
            lesson_datetime = datetime.strptime(message.text, "%d.%m.%Y %H:%M")
            if lesson_datetime <= datetime.now():
                await message.answer("❌ Время урока должно быть в будущем.")
                return
        except ValueError:
            await message.answer(
                "❌ Неверный формат.\n"
                "Используйте: ДД.ММ.ГГГГ ЧЧ:ММ\n"
                "Например: 20.08.2025 15:00"
            )
            return

        data = await state.get_data()
        student_id = data['student_id']

        # Получаем стоимость урока
        tutor_info = await Database.get_tutor(message.from_user.id)
        cost = tutor_info[4] if tutor_info else 1000

        # Добавляем урок
        success = await Database.add_lesson(
            student_id=student_id,
            tutor_id=message.from_user.id,
            lesson_date=lesson_datetime.strftime("%Y-%m-%d"),
            lesson_time=lesson_datetime.strftime("%H:%M"),
            cost=cost
        )

        if success:
            # Отправляем уведомление ученику
            student = await Database.get_user(student_id)
            student_name = student[2] if student else f"Ученик {student_id}"

            await notification_service.notify_lesson_added(
                student_id,
                lesson_datetime.strftime("%d.%m.%Y %H:%M"),
                tutor_info[1] if tutor_info else "Репетитор"
            )

            await message.answer(
                f"✅ <b>Урок добавлен!</b>\n\n"
                f"👨‍🎓 <b>Ученик:</b> {student_name}\n"
                f"📅 <b>Дата:</b> {lesson_datetime.strftime('%d.%m.%Y')}\n"
                f"🕐 <b>Время:</b> {lesson_datetime.strftime('%H:%M')}\n"
                f"💰 <b>Стоимость:</b> {cost} руб.\n\n"
                f"📨 Ученик получил уведомление о новом уроке.",
                reply_markup=get_admin_menu_keyboard()
            )
        else:
            await message.answer(
                "❌ Произошла ошибка при добавлении урока.",
                reply_markup=get_admin_menu_keyboard()
            )

        await state.clear()

    except Exception as e:
        logger.error(f"❌ Ошибка в process_lesson_datetime: {e}")
        await message.answer("❌ Произошла ошибка при добавлении урока.")


# ИСПРАВЛЕНО: Участники группы
@router.callback_query(F.data.startswith("group_members_"))
async def show_group_members(callback: CallbackQuery, state: FSMContext):
    """Показать участников группы"""
    try:
        group_id = int(callback.data.split("_")[2])

        # Получаем информацию о группе
        group = await Database.get_group_by_id(group_id)
        if not group:
            await callback.message.edit_text("❌ Группа не найдена.")
            await callback.answer()
            return

        group_name = group[2]  # name

        # Получаем участников группы
        members = await Database.get_group_members(group_id)

        members_text = f"👥 <b>Участники группы {group_name}</b>\n\n"

        if members:
            members_text += f"📋 <b>Участников: {len(members)}</b>\n\n"
            for i, member in enumerate(members, 1):
                student_id = member[2]  # student_id
                full_name = member[5]  # full_name
                username = member[6]  # username

                name = full_name or username or f"Ученик {student_id}"
                members_text += f"{i}. 👨‍🎓 {name} (@{username or 'без username'})\n"
        else:
            members_text += "📭 <b>В группе нет участников</b>\n"

        # Создаем клавиатуру
        builder = InlineKeyboardBuilder()
        builder.add(
            InlineKeyboardButton(text="📅 К расписанию", callback_data=f"schedule_group_{group_id}"),
            InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_schedule")
        )
        builder.adjust(1)

        await callback.message.edit_text(members_text, reply_markup=builder.as_markup())
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в show_group_members: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(F.data == "back_to_schedule")
async def back_to_schedule_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат к меню управления расписанием"""
    try:
        await state.clear()

        schedule_text = """📊 <b>Управление расписанием</b>

🔧 <b>Доступные действия:</b>
• ➕ Добавить урок для ученика
• 📅 Настроить стандартное расписание
• 🔄 Перенести урок
• ❌ Отменить урок
• 📅 Просмотреть расписание
• 🕐 Управление свободными окнами

💡 <b>Выберите ученика или группу для работы с расписанием:</b>"""

        # Получаем учеников И группы
        students_and_groups = await Database.get_tutor_students_and_groups(callback.from_user.id)
        if not students_and_groups:
            await callback.message.edit_text(
                "👥 <b>У вас пока нет учеников и групп.</b>"
            )
            await callback.answer()
            return

        # Создаем клавиатуру с учениками и группами
        builder = InlineKeyboardBuilder()
        for item in students_and_groups:
            item_id, username, full_name, role, item_type = item
            if item_type == "group":
                # Для группы
                builder.add(InlineKeyboardButton(
                    text=f"👥 {full_name}",
                    callback_data=f"schedule_group_{item_id.replace('group_', '')}"
                ))
            else:
                # Для ученика
                name = full_name or username or f"Ученик {item_id}"
                builder.add(InlineKeyboardButton(
                    text=f"👤 {name}",
                    callback_data=f"schedule_student_{item_id}"
                ))
        builder.adjust(1)

        await callback.message.edit_text(schedule_text, reply_markup=builder.as_markup())
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в back_to_schedule_menu: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


# СВОБОДНЫЕ ОКНА
@router.message(F.text == "🕐 Свободные окна")
async def free_slots_menu(message: Message, state: FSMContext):
    """Меню управления свободными окнами"""
    try:
        if not await check_admin_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав репетитора.")
            return

        await state.clear()

        # Получаем текущие свободные слоты
        slots = await Database.get_available_slots(message.from_user.id)

        slots_text = "🕐 <b>Управление свободными окнами</b>\n\n"

        if slots:
            slots_text += "📅 <b>Ваши свободные окна:</b>\n"
            for slot in slots[:10]:  # Показываем первые 10
                slot_date = slot[2]
                slot_time = slot[3]
                try:
                    date_obj = datetime.strptime(slot_date, "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%d.%m.%Y")
                    day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date_obj.weekday()]
                    slots_text += f"• {formatted_date} ({day_name}) в {slot_time}\n"
                except:
                    slots_text += f"• {slot_date} в {slot_time}\n"

            if len(slots) > 10:
                slots_text += f"... и еще {len(slots) - 10} слотов\n"
        else:
            slots_text += "📭 У вас пока нет свободных окон.\n"

        slots_text += "\n🔧 <b>Действия:</b>\n"
        slots_text += "• ➕ Добавить свободное окно\n"
        slots_text += "• 📋 Показать все окна\n"
        slots_text += "• 🗑️ Удалить окно\n\n"
        slots_text += "💡 Ученики смогут записываться на ваши свободные окна"

        await message.answer(slots_text, reply_markup=get_free_slots_keyboard())

    except Exception as e:
        logger.error(f"❌ Ошибка в free_slots_menu: {e}")
        await message.answer("❌ Произошла ошибка при открытии свободных окон.")


@router.message(F.text == "➕ Добавить окно")
async def add_slot_start(message: Message, state: FSMContext):
    """Начало добавления свободного окна"""
    try:
        if not await check_admin_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав репетитора.")
            return

        await message.answer(
            "📅 <b>Добавление свободного окна</b>\n\n"
            "Введите дату и время в формате:\n"
            "<b>ДД.ММ.ГГГГ ЧЧ:ММ</b>\n\n"
            "💡 <i>Например: 15.01.2025 14:30</i>",
            reply_markup=get_cancel_button()
        )
        await state.set_state(ScheduleStates.waiting_for_slot_datetime)

    except Exception as e:
        logger.error(f"❌ Ошибка в add_slot_start: {e}")
        await message.answer("❌ Произошла ошибка.")


@router.message(ScheduleStates.waiting_for_slot_datetime)
async def process_slot_datetime(message: Message, state: FSMContext):
    """Обработка даты и времени слота"""
    try:
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("🚫 Добавление окна отменено.", reply_markup=get_admin_menu_keyboard())
            return

        try:
            slot_datetime = datetime.strptime(message.text, "%d.%m.%Y %H:%M")
            if slot_datetime <= datetime.now():
                await message.answer("❌ Время должно быть в будущем.")
                return
        except ValueError:
            await message.answer(
                "❌ Неверный формат.\n"
                "Используйте: ДД.ММ.ГГГГ ЧЧ:ММ\n"
                "Например: 15.01.2025 14:30"
            )
            return

        # Добавляем слот в базу данных
        success = await Database.add_available_slot(
            tutor_id=message.from_user.id,
            slot_date=slot_datetime.strftime("%Y-%m-%d"),
            slot_time=slot_datetime.strftime("%H:%M")
        )

        if success:
            await message.answer(
                f"✅ <b>Свободное окно добавлено!</b>\n\n"
                f"📅 <b>Дата:</b> {slot_datetime.strftime('%d.%m.%Y')}\n"
                f"🕐 <b>Время:</b> {slot_datetime.strftime('%H:%M')}\n\n"
                f"👨‍🎓 Ученики смогут записаться на это время.",
                reply_markup=get_admin_menu_keyboard()
            )
        else:
            await message.answer(
                "❌ Произошла ошибка при добавлении окна. Попробуйте позже.",
                reply_markup=get_admin_menu_keyboard()
            )

        await state.clear()

    except Exception as e:
        logger.error(f"❌ Ошибка в process_slot_datetime: {e}")
        await message.answer("❌ Произошла ошибка при добавлении окна.")


# МОИ УЧЕНИКИ
@router.message(F.text == "👥 Мои ученики")
async def my_students_menu(message: Message, state: FSMContext):
    """Меню учеников репетитора"""
    try:
        if not await check_admin_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав репетитора.")
            return

        await state.clear()
        students = await Database.get_tutor_students(message.from_user.id)

        if not students:
            await message.answer(
                "👥 <b>У вас пока нет учеников.</b>\n\n"
                "Когда ученики подадут заявки и вы их примете, они появятся здесь.",
                reply_markup=get_admin_menu_keyboard()
            )
            return

        students_text = f"👥 <b>Ваши ученики ({len(students)})</b>\n\n"

        active_students = [s for s in students if s[3] != 'archived']
        archived_students = [s for s in students if s[3] == 'archived']

        if active_students:
            students_text += "✅ <b>Активные ученики:</b>\n"
            for student in active_students:
                student_id, username, full_name, role = student
                students_text += f"👨‍🎓 {full_name} (@{username or 'без username'})\n"
            students_text += "\n"

        if archived_students:
            students_text += f"📁 <b>В архиве:</b> {len(archived_students)} учеников\n\n"

        students_text += "💡 Нажмите на ученика для просмотра расписания и управления:"

        await message.answer(
            students_text,
            reply_markup=await get_students_keyboard(message.from_user.id, "view")
        )

    except Exception as e:
        logger.error(f"❌ Ошибка в my_students_menu: {e}")
        await message.answer("❌ Произошла ошибка при получении списка учеников.")


# ИСПРАВЛЕНО: СООБЩЕНИЯ
@router.message(F.text == student_menu.MESSAGES)
async def messages_menu(message: Message, state: FSMContext):
    """Меню сообщений для репетитора"""
    try:
        if not await check_admin_rights(message.from_user.id):
            await message.answer("❌ У вас нет прав репетитора.")
            return

        await state.clear()
        students = await Database.get_tutor_students(message.from_user.id)

        if not students:
            await message.answer(
                "📭 <b>У вас пока нет учеников для переписки.</b>",
                reply_markup=get_admin_menu_keyboard()
            )
            return

        students_text = "💬 <b>Выберите ученика для переписки:</b>\n\n"

        # Создаем клавиатуру с учениками
        builder = InlineKeyboardBuilder()
        for student in students:
            if student[3] != 'archived':
                student_id, username, full_name, role = student
                name = full_name or username or f"Ученик {student_id}"
                students_text += f"👨‍🎓 {name} (@{username or 'без username'})\n"

                builder.add(InlineKeyboardButton(
                    text=f"💬 {name}",
                    callback_data=f"message_student_{student_id}"
                ))

        builder.adjust(1)
        students_text += "\n💡 Выберите ученика для начала переписки:"

        await message.answer(students_text, reply_markup=builder.as_markup())
        await state.set_state(MessageStates.selecting_student)

    except Exception as e:
        logger.error(f"❌ Ошибка в messages_menu: {e}")
        await message.answer("❌ Произошла ошибка при открытии сообщений.")


@router.callback_query(F.data.startswith("message_student_"))
async def select_student_for_message(callback: CallbackQuery, state: FSMContext):
    """Выбор ученика для сообщения"""
    try:
        student_id = int(callback.data.split("_")[2])

        # Получаем информацию об ученике
        student = await Database.get_user(student_id)
        if not student:
            await callback.message.edit_text("❌ Ученик не найден.")
            await callback.answer()
            return

        student_name = student[2] or student[1] or f"Ученик {student_id}"

        # Получаем историю сообщений
        messages_history = await Database.get_message_history(callback.from_user.id, student_id, 10)

        messages_text = f"💬 <b>Переписка с {student_name}</b>\n\n"

        if messages_history:
            messages_text += "📝 <b>Последние сообщения:</b>\n"
            for msg in reversed(messages_history[-5:]):  # Показываем последние 5
                sender_id, recipient_id, message_type, content, file_id, sent_at, is_read = msg[1:8]

                try:
                    date_obj = datetime.fromisoformat(sent_at.replace(' ', 'T'))
                    formatted_time = date_obj.strftime("%d.%m %H:%M")
                except:
                    formatted_time = sent_at

                sender = "Вы" if sender_id == callback.from_user.id else student_name
                preview = content[:30] + "..." if len(content) > 30 else content

                messages_text += f"👤 <b>{sender}</b> ({formatted_time})\n"
                messages_text += f"📝 {preview}\n\n"
        else:
            messages_text += "📭 Сообщений пока нет.\n\n"

        messages_text += "💡 Выберите действие:"

        # Создаем клавиатуру
        builder = InlineKeyboardBuilder()
        builder.add(
            InlineKeyboardButton(text="📝 Написать сообщение", callback_data=f"write_to_student_{student_id}"),
            InlineKeyboardButton(text="📋 Вся история", callback_data=f"full_history_student_{student_id}"),
            InlineKeyboardButton(text="🔙 К списку учеников", callback_data="back_to_messages")
        )
        builder.adjust(2, 1)

        await callback.message.edit_text(messages_text, reply_markup=builder.as_markup())
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в select_student_for_message: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(F.data.startswith("send_message_"))
async def start_send_message(callback: CallbackQuery, state: FSMContext):
    """Начало отправки сообщения ученику"""
    try:
        student_id = int(callback.data.split("_")[2])
        await state.update_data(recipient_id=student_id)

        student = await Database.get_user(student_id)
        student_name = student[2] if student else f"Ученик {student_id}"

        await callback.message.edit_text(
            f"💬 <b>Сообщение для {student_name}</b>\n\n"
            f"📝 Выберите тип сообщения:",
            reply_markup=get_message_type_keyboard(include_cancel=True)
        )
        await state.set_state(MessageStates.waiting_for_message_type)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в start_send_message: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(F.data.startswith("msg_"))
async def select_message_type(callback: CallbackQuery, state: FSMContext):
    """Выбор типа сообщения"""
    try:
        message_type = callback.data.split("_")[1]

        if message_type == "cancel":
            await state.clear()
            await callback.message.edit_text("🚫 Отправка сообщения отменена.")
            await callback.answer()
            return

        await state.update_data(message_type=message_type)

        type_names = {
            "text": "текстовое сообщение",
            "voice": "голосовое сообщение",
            "photo": "фото",
            "file": "файл",
            "video": "видео"
        }

        await callback.message.edit_text(
            f"📝 <b>Отправка сообщения</b>\n\n"
            f"Отправьте {type_names.get(message_type, 'сообщение')}:"
        )
        await state.set_state(MessageStates.waiting_for_message_content)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в select_message_type: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.message(MessageStates.waiting_for_message_content)
async def process_message_content(message: Message, state: FSMContext):
    """Обработка содержимого сообщения"""
    try:
        data = await state.get_data()
        recipient_id = data.get("recipient_id")
        message_type = data.get("message_type", "text")

        content = ""
        file_id = None

        if message_type == "text" and message.text:
            content = message.text
        elif message_type == "voice" and message.voice:
            content = "Голосовое сообщение"
            file_id = message.voice.file_id
        elif message_type == "photo" and message.photo:
            content = message.caption or "Фото"
            file_id = message.photo[-1].file_id
        elif message_type == "video" and message.video:
            content = message.caption or "Видео"
            file_id = message.video.file_id
        elif message_type == "file" and message.document:
            content = message.document.file_name or "Файл"
            file_id = message.document.file_id
        else:
            await message.answer("❌ Неподдерживаемый тип сообщения")

        # Отправляем сообщение
        success = await Database.send_message(
            sender_id=message.from_user.id,
            recipient_id=recipient_id,
            message_type=message_type,
            content=content,
            file_id=file_id
        )

        if success:
            await message.answer(
                f"✅ <b>Сообщение отправлено!</b>\n\n"
                f"👨‍🎓 <b>Ученик:</b> {recipient_id}\n"
                f"📝 <b>Содержимое:</b> {content[:30] + '...' if len(content) > 30 else content}",
                reply_markup=get_admin_menu_keyboard()
            )
        else:
            await message.answer(
                "❌ Произошла ошибка при отправке сообщения.",
                reply_markup=get_admin_menu_keyboard()
            )

        await state.clear()

    except Exception as e:
        logger.error(f"❌ Ошибка в process_message_content: {e}")
        await message.answer("❌ Произошла ошибка при отправке сообщения.")


@router.callback_query(F.data.startswith("reschedule_lesson_"))
async def reschedule_lesson_select(callback: CallbackQuery, state: FSMContext):
    """Выбор урока для переноса"""
    try:
        parts = callback.data.split("_")
        lesson_id = int(parts[2])
        student_id = int(parts[3])

        await state.update_data(lesson_id=lesson_id, student_id=student_id)

        await callback.message.edit_text(
            "📅 <b>Новая дата и время урока</b>\n\n"
            "Введите новую дату и время в формате:\n"
            "<b>ДД.ММ.ГГГГ ЧЧ:ММ</b>\n\n"
            "💡 <i>Например: 25.08.2025 16:00</i>"
        )
        await state.set_state(RescheduleStates.waiting_for_new_slot)
        await callback.answer()

    except Exception as e:
        logger.error(f"❌ Ошибка в reschedule_lesson_select: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")
        await callback.answer()


@router.callback_query(F.data.startswith("accept_"))
async def accept_student_request(callback: CallbackQuery, state: FSMContext):
    """Принятие заявки ученика"""
    try:
        request_id = int(callback.data.split("_")[1])

        # Получаем заявку
        request = await Database.get_request_by_id(request_id)
        if not request:
            await callback.message.edit_text("❌ Заявка не найдена.")
            await callback.answer()
            return

        student_id = request[1]

        # Обновляем статус заявки
        await Database.process_student_request(request_id, "approved")

        # Обновляем роль ученика
        await Database.update_user_role(student_id, ROLES["STUDENT"])

        # Получаем информацию об ученике и репетиторе
        student = await Database.get_user(student_id)
        tutor_info = await Database.get_tutor(callback.from_user.id)

        student_name = student[2] if student else f"Ученик {student_id}"
        tutor_name = tutor_info[1] if tutor_info else "Репетитор"

        await notification_service.notify_request_approved(callback.bot, student_id, tutor_name)

        await callback.message.edit_text(
            f"✅ <b>Заявка принята!</b>\n\n"
            f"👨‍🎓 <b>Ученик:</b> {student_name}\n\n"
            f"🎉 Ученик теперь в вашем списке учеников.\n"
            f"📨 Ученик получил уведомление о принятии заявки."
        )
        await callback.answer("✅ Заявка принята!")

    except Exception as e:
        logger.error(f"❌ Ошибка в accept_student_request: {e}")
        await callback.message.edit_text("❌ Произошла ошибка при принятии заявки.")
        await callback.answer()
