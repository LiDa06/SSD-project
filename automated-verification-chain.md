# Автоматизированные проверки

## Версии и воспроизведение

Командная основа аудита: `d3b312323709a4d60c46942f5505cbbf5744c43d`.
## AVC-01. Статическая проверка Python

M1 добавила [workflow Ruff](.github/workflows/sast.yml), первичный JSON и манифест. M3 связал результат с реестром. Личный вклад: [CONTRIBUTIONS.md](CONTRIBUTIONS.md).

Инструмент: Ruff 0.5.0, встроенные правила `S`, настройки проекта отключены. Область: только `code/app`. Команда из корня: `ruff check --isolated --select S --output-format json code/app`. Код `0` означает отсутствие совпадений; `1` означает сигналы для разбора, код больше `1` означает ошибку выполнения.

Первичный результат: [SR09](evidence/raw/sr09-sast/ruff.json), [исходники](evidence/raw/sr09-sast/sources.sha256). Повтор: [Ruff SR14](evidence/raw/sr14-test/ruff.json), [версия инструмента](evidence/raw/sr14-test/ruff-version.txt). В обоих JSON нет находок. Исправление по сигналу Ruff не требовалось. Между этими этапами код менялся, поэтому вывод SR09 не переносится без повторной проверки.

В аудите Ruff 0.5.0 повторён на `app` собранного тестового образа с теми же правилами: [JSON](evidence/raw/review-2026-12-12/ruff.json), [версия](evidence/raw/review-2026-12-12/ruff-version.txt), [код 0](evidence/raw/review-2026-12-12/ruff-exit-code.txt). Совпадений нет.

Ruff проверяет известные шаблоны кода. Права владельца, исполнителя и гонки PostgreSQL подтверждаются [тестами поведения](defect-evidence-chain.md). Скрипты, тестовые модули, Dockerfile и Compose в область Ruff не входят.

## AVC-02. Поиск секретов в истории

M2 добавил [workflow](.github/workflows/secrets.yml), [скрипт](code/scripts/check-secrets.sh) и [сохранение безопасных метаданных](code/scripts/secret_metadata.py). Используется Gitleaks 8.30.1 со встроенными правилами, `--log-opts=--all`, полным клоном и редактированием значений. Из корня выполняется `bash code/scripts/check-secrets.sh`.

Исходный результат SR09: [коммит](evidence/raw/sr09/commit.txt), [доступные ссылки](evidence/raw/sr09/refs.txt), [отчёт](evidence/raw/sr09/findings.json), [код 0](evidence/raw/sr09/exit-code.txt). Повтор SR14: [ссылки](evidence/raw/sr14-supply/refs.txt), [отчёт](evidence/raw/sr14-supply/gitleaks.json), [код 23](evidence/raw/sr14-supply/gitleaks-exit-code.txt). Код 23 означает находки, а не технический сбой.

В повторе шесть совпадений `generic-api-key` указывают на `GPG_KEY` в метаданных официального Python-образа. [Проверка строк](evidence/raw/sr14-supply/gitleaks-triage.json) связывает их с публичным отпечатком ключа подписи. Решение [F-01](findings-register.md#f-01-проверка-истории): ложные совпадения, отчёты сохраняются. Удалять их из истории как действующие секреты оснований нет.

Новый коммит добавляет новую область истории. Полный поиск повторяется после слияния; удалённые ссылки и неизвестные шаблонам секреты не покрываются. Успешный job сохраняет сигналы для триажа и сам по себе не означает нулевой риск утечки.

## AVC-03. Зависимости, SBOM и образы

M1 добавила исходный SCA, M2 добавил SBOM и уточнил SCA, M3 подготовил image scanning, обновление базовых пакетов и привязку к образу. Workflow: [supply.yml](.github/workflows/supply.yml); скрипт SCA: [sca.sh](code/scripts/sca.sh). Инструмент: Trivy 0.76.2; [база SR14](evidence/raw/sr14-supply/trivy-db.json).

SCA проверяет фактически установленные Python-пакеты API. SBOM CycloneDX описывает состав каждого образа. Image scanning проверяет API и PostgreSQL, включая системные пакеты. Для повторения образ сохраняется через `docker save`, затем проверяется Trivy с `--input`, `--scanners vuln`, `--format json` и общей загруженной базой. Эти команды, генерация CycloneDX и сохранение версий приведены в workflow.

Историческая находка `F-04`: `libzstd1 1.5.7+dfsg-1` и pip 25.0.1 в Debian-образе. Сохранены [до](evidence/raw/sr11-image/before.json), [после](evidence/raw/sr11-image/after.json), [ID до](evidence/raw/sr11-image/before-id.txt), [ID после](evidence/raw/sr11-image/after-id.txt) и [штатный запуск](evidence/raw/sr11-image/smoke.json). Версия `libzstd1` после изменения: `1.5.7+dfsg-1+deb13u1`, pip: 26.3. Сигналы прежних версий исчезли, остальные были вынесены в `F-03`.

SR14 использует Alpine и отдельный runtime без pip. Отчёты [API](evidence/raw/sr14-supply/api-scan.json) и [PostgreSQL](evidence/raw/sr14-supply/db-scan.json) содержат Image ID из [записи сборки](evidence/raw/sr14-build/image-ids.txt). В сохранённых отчётах нет совпадений по уязвимостям. [SCA](evidence/raw/sr14-supply/sca.json) относится к [этому списку пакетов](evidence/raw/sr14-supply/requirements.txt). SBOM содержит [67 компонентов API](evidence/raw/sr14-supply/api-sbom.json) и [47 компонентов БД](evidence/raw/sr14-supply/db-sbom.json).

Решения по пакетам: [F-03](findings-register.md#f-03-уязвимые-компоненты-образов) и [F-04](findings-register.md#f-04-версии-libzstd1-и-pip-в-сборке-sr11). Отсутствие совпадений ограничено датой базы и возможностями обнаружения. Обновление пакетов через `apk upgrade` может изменить состав новой сборки при том же Dockerfile; при пересборке нужны новые ID, SBOM и отчёты.

## AVC-04. Пассивная проверка API

M1 подготовила контракт, тест и исправление заголовка; M2 добавил [HTTP-сценарии](code/scripts/record_http.py), [ZAP-клиент](code/scripts/zap_passive.py) и [запуск](code/scripts/zap-passive.sh); M3 связал стенд и отчёты с образом.

ZAP 2.17.1 работает в режиме `safe`, область `http://api:8000/.*`, обработка только внутри этой области. API и PostgreSQL находятся в одноразовой сети Compose. Сотрудник создаётся локальной командой, клиент регистрируется через API; токены выдаются обычным входом. Через прокси выполнено 18 штатных запросов, 12 с действующей сессией. Скрипт проверяет ожидаемые HTTP-коды и дожидается пустой очереди пассивной проверки.

Первичный результат: [до изменения](evidence/raw/sr12-zap/before.json). Сигнал: правило 10021 для 12 сочетаний метода и маршрута. Отсутствие заголовка независимо подтвердил [падающий тест](evidence/raw/sr12-header/pytest-before.xml). После [исправления](evidence/response-media-type.md) прошли [26 тестов](evidence/raw/sr12/pytest-postgresql.xml), правило 10021 отсутствует в [повторе](evidence/raw/sr12-zap/after.json). [SR14](evidence/raw/sr14-test/zap.json) также содержит 18 запросов и четыре информационные записи 10111/10112 об обмене при входе и регистрации.

Решение: `F-02` исправлена в проверенных исторических образах; информационные записи сохранены. Пассивное наблюдение штатных запросов не проверяет запрет доступа для другой роли, отзыв полномочий, откат или гонки. Эти свойства проверяются отдельно в [DEC-01, DEC-02, DEC-03](defect-evidence-chain.md). Активное сканирование и внешний HTTPS не входят в область.

## AVC-05. Сбой воспроизводимости workflow

На командном SHA [запуск supply](https://github.com/LiDa06/SSD-project/actions/runs/48971724415) завершился до создания jobs. В `jobs.verify.env` использовался контекст `runner.temp`, недоступный на этом уровне. Допустимые контексты перечислены в [документации GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#context-availability).

В рабочей копии путь задаётся первым шагом через `$RUNNER_TEMP` и `$GITHUB_ENV`. Добавлены явный Python 3.12, манифест исходников, ID тестового образа и сохранение логов с очисткой Compose отдельным шагом `always()`. Сборка, сканирование, проверка ограничений, тесты и DAST теперь видны как отдельные шаги.

[actionlint 1.7.12](evidence/raw/review-2026-12-12/actionlint.json) воспроизвёл ошибку исходной версии и принял четыре итоговых workflow. [Семь shell-фрагментов](evidence/raw/review-2026-12-12/bash-syntax.json) прошли `bash -n`. В собранном тестовом образе на PostgreSQL 16.16 прошли [35 тестов без пропусков](evidence/raw/review-2026-12-12/pytest-postgresql.xml).

Исправление структуры workflow не является успешным запуском GitHub Actions. Фактическое состояние локальных проверок и необходимость повтора на итоговом SHA приведены в [аудите](audit-ek3.md) и [решении о выпуске](release-decision.md).
