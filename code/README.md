# Локальный запуск

## Окружение

Нужны Docker Engine и Docker Compose v2. Образы собираются для Linux amd64. Для HTTP-проверки со стороны хоста нужен Python 3.12. Команды выполняются из каталога `code`.

## Запуск

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose --env-file .env up --build --wait
python scripts/smoke.py
```

Ответ `GET http://127.0.0.1:8000/health` содержит `{"status":"ok","database":"ok"}`. Swagger UI доступен по адресу `http://127.0.0.1:8000/docs`. Порт PostgreSQL на хосте не публикуется.

Значения в `.env.example` рассчитаны на синтетические данные. При запуске `db-provision` выдаёт отдельной роли приложения права на таблицы и последовательности. При повторном запуске ранее созданные записи остаются в томе. Для существующего тома используются прежние имя базы и учётная запись `POSTGRES_USER`. Параметры `APP_DB_USER` и `APP_DB_PASSWORD` задаются отдельно. Для локального пароля приложения используйте буквы, цифры и знаки `-`, `_`, `.`, `~`, чтобы его можно было включить в URL подключения.

## Проверка ядра

1. Создайте учебную учётную запись сотрудника командой `docker compose exec api python -m app.create_employee demo-employee`.
2. Выполните `POST /sessions` от сотрудника, введите токен через Authorize и создайте товар в `POST /products`. Цена передаётся в копейках, например `130`.
3. Зарегистрируйте клиента в `POST /accounts`, войдите и замените токен в Swagger. Оформите заказ в `POST /orders`.
4. От имени сотрудника откройте `GET /staff/orders`, примите заказ и завершите обработку. При чтении от клиента заказ будет иметь статус `Completed`.

Команда `docker compose down` останавливает сервисы, сохраняя учебный том.

## Повтор проверки кандидата

`docker compose exec -T api python -m app.check_runtime` выводит права пользователя контейнера и роли PostgreSQL. Полный цикл описан в [workflow Release checks](../.github/workflows/supply.yml). В нём собираются образы API, PostgreSQL и тестов, сверяются идентификаторы запущенных образов, запускаются тесты с PostgreSQL, SCA, SBOM, Trivy и пассивный ZAP. Отдельные [SAST](../.github/workflows/sast.yml) и [Gitleaks](../.github/workflows/secrets.yml) сохраняют результаты по тому же SHA. Состав Python закреплён в `requirements.lock`, зависимости тестов в `requirements-test.lock`.
