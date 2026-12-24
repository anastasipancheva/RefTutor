"""Issue #2. Проверяем открытие и обновление заявок через публичные обработчики."""
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from handlers import common


def application(request_id, name="Анна", status="pending", subject="Физика"):
    return (request_id, 82, 21, status, "2026-10-01", name, 15, "МСК", subject)


def callbacks(keyboard):
    return [[button.callback_data for button in row] for row in keyboard.inline_keyboard]


class RequestListTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.user = AsyncMock(return_value=(21, None, "Иван", "admin"))
        self.query = AsyncMock()
        for name, mock in (("get_user", self.user), ("get_student_requests_for_tutor", self.query)):
            replacement = patch.object(common.Database, name, mock)
            replacement.start()
            self.addCleanup(replacement.stop)

    async def show(self, rows, *, refresh=False):
        event = AsyncMock()
        event.from_user.id = 21
        self.query.return_value = rows
        if refresh:
            await common.refresh_requests_list(event)
            response = event.message.edit_text
        else:
            await common.handle_student_requests(event, AsyncMock())
            response = event.answer
        response.assert_awaited_once()
        return response.await_args.args[0], response.await_args.kwargs.get("reply_markup")

    async def test_no_requests(self):
        """Корректные данные. У репетитора пока нет заявок."""
        text, keyboard = await self.show([])
        self.assertIn("нет новых заявок", text)
        self.assertEqual(keyboard, common.get_main_menu_keyboard("admin"))

    async def test_one_request(self):
        """Корректные данные. Минимальный непустой список содержит одну полную карточку."""
        text, keyboard = await self.show([application(157)])
        for value in ("Анна", "Физика", "15 лет", "МСК", "2026-10-01", "⏳"):
            self.assertIn(value, text)
        self.assertEqual(callbacks(keyboard)[-1], ["refresh_requests"])

    async def test_exactly_five(self):
        """Граничное значение. Пятая заявка ещё видна вместе с обеими кнопками."""
        rows = [application(100 + i, f"Ученик {i}") for i in range(1, 6)]
        text, keyboard = await self.show(rows)
        self.assertEqual(text.count("Ученик "), 5)
        self.assertIn("Ученик 5", text)
        self.assertEqual(callbacks(keyboard)[4], ["approve_request_105", "reject_request_105"])

    async def test_sixth_hidden(self):
        """За границей. Шестая заявка не добавляет ни карточку, ни кнопки."""
        rows = [application(100 + i, f"Ученик {i}") for i in range(1, 7)]
        text, keyboard = await self.show(rows, refresh=True)
        self.assertNotIn("Ученик 6", text)
        self.assertEqual(text.count("Ученик "), 5)
        expected = [[f"approve_request_{n}", f"reject_request_{n}"] for n in range(101, 106)]
        self.assertEqual(callbacks(keyboard), expected + [["refresh_requests"]])

    async def test_actions_use_request_id(self):
        """Поток данных. В кнопки попадает ID заявки 157, а не номер строки 1 или ID ученика 82."""
        _, keyboard = await self.show([application(157)])
        self.assertEqual(callbacks(keyboard)[0], ["approve_request_157", "reject_request_157"])

    async def test_refresh_uses_current_tutor_id(self):
        """Поток данных. ID из события обновления передаётся в оба запроса."""
        self.user.return_value = (739, None, "Олег", "admin")
        event = AsyncMock()
        event.from_user.id = 739
        self.query.return_value = []
        await common.refresh_requests_list(event)
        self.user.assert_awaited_once_with(739)
        self.query.assert_awaited_once_with(739)
        event.message.edit_text.assert_awaited_once()
        self.assertIn("нет новых заявок", event.message.edit_text.await_args.args[0])

    async def test_approved_no_actions(self):
        """Базисное тестирование. Ветка уже принятой заявки пропускает создание кнопок решения."""
        text, keyboard = await self.show([application(157, status="approved")])
        self.assertIn("✅", text)
        self.assertEqual(callbacks(keyboard), [["refresh_requests"]])

    async def test_student_cannot_read_list(self):
        """Базисное тестирование. Отказ в доступе завершает обработчик до чтения заявок."""
        self.user.return_value = (21, None, "Иван", "student")
        text, _ = await self.show([application(157)])
        self.assertIn("нет доступа", text)
        self.query.assert_not_awaited()

    async def test_incomplete_row_reports_error(self):
        """Ошибочные данные. В строке БД отсутствует последнее обязательное поле."""
        incomplete = application(157)[:-1]
        with self.assertLogs(common.logger, level="ERROR"):
            text, keyboard = await self.show([incomplete])
        self.query.assert_awaited_once_with(21)
        self.assertIn("ошибка при загрузке заявок", text)
        self.assertIsNone(keyboard)

    async def test_refresh_preserves_format(self):
        """Предугадывание ошибок. Две реализации могут по-разному оформить смешанный список."""
        rows = [application(91, "Ира", "approved"), application(157, "Анна")]
        opened = await self.show(rows)
        refreshed = await self.show(rows, refresh=True)
        self.assertEqual(opened, refreshed)
        self.assertIn("Ира", opened[0])
        self.assertIn("Анна", opened[0])
        self.assertEqual(callbacks(opened[1]), [
            ["approve_request_157", "reject_request_157"], ["refresh_requests"]
        ])
