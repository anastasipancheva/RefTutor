# RefTutor

Telegram-бот для репетиторов и учеников. Для локального запуска нужен Python 3.9-3.12.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

В локальном файле `.env` задайте `BOT_TOKEN` и через запятую укажите числовые Telegram ID администраторов в `SUPERADMIN_IDS`. Не публикуйте этот файл.

Запустите `python main.py` из корня проекта и отправьте боту `/start`. SQLite создаст базу при первом запуске. Для одного токена запускайте только один экземпляр бота.
