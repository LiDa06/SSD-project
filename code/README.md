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

`docker compose exec -T api python -m app.check_runtime` проверяет права пользователя контейнера и роли PostgreSQL. Ожидаются ненулевой UID, нулевые effective capabilities, `no_new_privileges: true` и `false` у административных флагов SQL-роли.

Полный цикл задан в [Release checks](../.github/workflows/supply.yml). Он собирает образы API, PostgreSQL и тестов, сверяет ID запущенных образов, затем выполняет тесты с PostgreSQL, SCA, SBOM, Trivy и пассивный ZAP. [Ruff](../.github/workflows/sast.yml) и [Gitleaks](../.github/workflows/secrets.yml) запускаются отдельно на том же SHA. Состав Python закреплён в `requirements.lock`, зависимости тестов в `requirements-test.lock`.

## Тесты с PostgreSQL

Из каталога `code` при работающем Compose-стенде:

```powershell
docker build --platform linux/amd64 --target test -t duck-orders-test:local .
$dbContainer = docker compose ps -q db
$network = docker inspect $dbContainer --format '{{range $name, $value := .NetworkSettings.Networks}}{{$name}}{{end}}'
New-Item -ItemType Directory -Force test-results | Out-Null
$report = (Resolve-Path test-results).Path
docker run --rm --network $network -v "${report}:/report" `
  -e TEST_DATABASE_URL=postgresql+psycopg://duck_user:duck_dev_password@db:5432/duck_orders `
  duck-orders-test:local python -m pytest -ra --junitxml=/report/pytest.xml
```

Строка подключения в примере соответствует `.env.example`. При других учебных настройках подставьте свою отдельную тестовую базу и её роль. Тестовая роль создаёт временные схемы; приложение продолжает работать от ограниченной роли `duck_api`. Используйте одноразовый стенд с синтетическими данными. Для текущего набора ожидаются 35 успешных тестов и отсутствие пропусков. Запуск без `TEST_DATABASE_URL` использует SQLite, где два конкурентных случая пропускаются.

## Отчёты и фиксируемая версия

В GitHub Actions откройте Actions, выберите SHA и проверьте завершение всех четырёх workflow. Из `release-<SHA>` сохраните commit, манифест исходников, ID трёх образов, версии средств, SCA, SBOM обоих образов, сканы, JUnit, runtime, smoke и ZAP. Остальные workflow сохраняют `tests-<SHA>`, `compose-<SHA>`, `sast-<SHA>` и `secrets-<SHA>`. Наличие файла workflow не подтверждает его выполнение.

В SAST и Gitleaks сигналы сохраняются для разбора. Код Gitleaks 23 означает находки; их статус устанавливается в [реестре](../findings-register.md). SBOM описывает состав и не заменяет отчёт об уязвимостях. Отсутствие совпадений Trivy ограничено датой базы.

В [индексе](../evidence-index.md) укажите итоговый SHA, ID образов и ссылки на результаты именно этого запуска. После изменений исходников, зависимостей, прав или области повторите затронутые проверки и пересмотрите решение о выпуске. Прежние отчёты в `evidence/raw` сохраняют свои версии и результаты.
