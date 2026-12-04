# Локальный запуск

## Окружение

Для стенда нужны Docker Engine с Linux-контейнерами и Docker Compose v2, для тестов вне Docker нужен Python 3.12. Команды после перехода из корня выполняются в каталоге `code`.

## Запуск

```powershell
cd code
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose run --build --rm api python -m app.bootstrap
docker compose up --build -d
curl.exe --fail http://localhost:8000/health
```

В Bash для копирования используется `test -f .env || cp .env.example .env`. Параметры из `.env.example` предназначены для учебного стенда. `app.bootstrap` создаёт отсутствующие таблицы.

`GET /health` возвращает `{"status":"ok","database":"ok"}`. Swagger UI доступен по адресу `http://127.0.0.1:8000/docs`.

## Проверка ядра

1. Учебная учётная запись сотрудника создаётся командой `docker compose exec api python -m app.create_employee demo-employee`. Пароль вводится в ответ на приглашение.
2. Для сотрудника в Swagger UI получается токен через `POST /sessions` и вводится в Authorize. Товар создаётся через `POST /products`. Цена указывается в копейках, например `130`.
3. Клиент регистрируется через `POST /accounts`. После входа токен в Swagger заменяется на клиентский. В `POST /orders` передаются идентификатор товара и количество. Заказ появляется в `GET /orders`.
4. С токеном сотрудника открывается `GET /staff/orders`, после чего последовательно вызываются принятие и завершение заказа. Обе операции дают `204`. Владелец видит статус `Completed`.

Команда `docker compose down` останавливает стенд. Данные остаются в томе PostgreSQL.

## Автоматические тесты

В отдельном Python-окружении устанавливаются зависимости и запускается набор тестов:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -ra
```

Без `TEST_DATABASE_URL` используется временная SQLite, а проверка перекрывающихся транзакций помечается как пропущенная. Для полного прогона задаётся URL отдельной PostgreSQL 16. Тестовой учётной записи требуется право создавать схемы. Схема каждой проверки удаляется после её завершения.
