# Минимальная запускаемая основа

## Окружение

Нужны Docker Engine с Linux-контейнерами и Docker Compose v2. В `.env.example` заданы параметры локального стенда. Рабочий файл `.env` создаётся в каталоге `code`.

## Запуск

В PowerShell из корня репозитория:

```powershell
cd code
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
docker compose ps
```

В Bash для копирования используется `test -f .env || cp .env.example .env`.

## Проверка

```powershell
curl.exe --fail http://localhost:8000/health
```

Если API отвечает и подключение к PostgreSQL работает, возвращается:

```json
{"status":"ok","database":"ok"}
```

Swagger UI открывается по адресу `http://localhost:8000/docs`. При ответе `503` состояние контейнеров видно в `docker compose ps`, журнал доступен через `docker compose logs api db`. Стенд останавливается командой `docker compose down`.
