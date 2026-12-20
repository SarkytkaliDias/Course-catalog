# Final submission — локальная защита без хостинга

**Репозиторий:** https://github.com/SarkytkaliDias/Course-catalog

Цель — показать рабочий проект из чистого клона на Docker Desktop/Compose. Публичный HTTPS-деплой сознательно не выполняется (DEP-05, максимум 2 балла по строке запуска). SEC-06 и SEC-11 в части публичной среды не объявляются подтверждёнными.

## 1. Запуск на Windows

Установить Docker Desktop, включить Linux containers и дождаться Engine running. После слияния финального PR открыть PowerShell:

```powershell
git clone https://github.com/SarkytkaliDias/Course-catalog.git
cd Course-catalog
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build --wait
docker compose ps
```

- Сайт: http://localhost:3000
- API Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health
- PostgreSQL внутри Compose, порт не публикуется.
- Локальные учебные аккаунты и AI: [README](../README.md).
- Не запускать down -v на БД с нужными данными.

## 2. Подтверждение на целевой среде

В отдельном Python 3.13 окружении на хосте, с mock AI и тестовой БД:

```powershell
python -m pip install httpx==0.28.1 websockets==17.4
docker compose exec -T api alembic check
python check_all.py
docker compose down
docker compose up --wait
python check_all.py
```

Убедиться, что БД и видео сохранились. GitHub Actions запускает проверки на PR и main. [Workflow](https://github.com/SarkytkaliDias/Course-catalog/actions/workflows/ci.yml). Статус должен быть зелёным, а не просто badge.

## 3. Осталось подтвердить

Отчёт предыдущего архива: 48/70 PASS, 22/70 NOT VERIFIED и два прогона 619/619 на Python 3.14/PostgreSQL 17.4. Это прежние результаты, не новая проверка на целевой среде. [REQUIREMENTS](REQUIREMENTS.md).

- Диас: UI-01–03 (loading, error, empty, 404; все формы; клавиатура и Lighthouse Accessibility >=90); frontend часть SEC-06 и SEC-07.
- Елдар: API-03 миграции PostgreSQL 18, SEC-10–13 секреты, production, логи и аудит зависимостей; серверные права.
- Жанат: DEP-01–04, QA-05 Docker/CI, AI-01/03/04 live OpenAI и отказоустойчивость каталога; возможные неполные ответы Tutor.
- Все трое: DOC-01/05, GIT-01/02 — реальные Issues/PR, review, README и TEAM с доказательствами.
- DEP-05: по выбранному способу сдачи не выполняется. Публичный адрес не выдумываем.

## 4. Защита

[DEMO.md](DEMO.md): 7 минут демонстрация, 5 минут архитектура, 8 минут вопросы. Покажите каталог, запись, видео и перемотку, прогресс, WebSocket в двух окнах, admin upload, AI Assistant, Tutor, профиль и PDF. Подготовьте offline fallback из docs/evidence.

## 5. GitHub и секреты

Основная ветка должна получать изменения через одобренные PR. Каждый участник работает со своего аккаунта над реальными задачами. Историю прошлых этапов не реконструируем искусственно. Не коммитить .env, реальные ключи и пароли, JWT, дампы пользователей или node_modules. Старые файлы и всю историю под SEC-10 нужно проверить отдельно: проверка свежего дерева ее не заменяет.
