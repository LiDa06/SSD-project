# Evidence Index

## Рассматриваемый кандидат

- Версия: Git-коммит [учебного кандидата](evidence/raw/sr14-build/commit.txt). Исходники и конфигурация записаны в [манифесте](evidence/raw/sr14-build/sources.sha256).
- Образ/сборка: [идентификаторы образов API, PostgreSQL и тестов](evidence/raw/sr14-build/image-ids.txt), Linux amd64.
- Стенд и граница проверки: локальная сеть Compose, API на `127.0.0.1:8000`, PostgreSQL 16.16, синтетические записи. [Параметры запущенных контейнеров](evidence/raw/sr14-test/deployment.json).
- Сводный реестр: [Findings & Decisions](findings-register.md).
- Решение о выпуске: [Release Decision](release-decision.md).

## Ключевые цепочки

| ID | Какое свойство подтверждаем, связи с T/SR/D | Фактическое свидетельство для кандидата | Вывод, ограничение или разрыв |
| --- | --- | --- | --- |
| E-01 | `T-01`, `T-02`, `T-04`, `T-05`, `T-07`, `T-09`. `SR-01`, `SR-03`, `SR-04`, `SR-05`, `SR-08` через `D-01` и `D-03`. | [Тесты с PostgreSQL](evidence/raw/sr14-test/pytest.xml), [чтение и отмена](evidence/customer-access.md), [проверка сессии](evidence/session.md). | Владелец получает доступ к своему заказу. Для действий сотрудника учитываются роль и назначение. Истёкшая сессия отклоняется. |
| E-02 | `T-03`, `T-08` и `SR-02`, `SR-07` через `D-02`, `D-04`. | [Тесты расчёта, схемы и отката](evidence/raw/sr14-test/pytest.xml), [разбор целостности заказа](evidence/order-integrity.md). | Цена сохраняется после изменения каталога. При отказе записи позиции транзакция откатывается целиком. |
| E-03 | `T-06`, `SR-06`, `D-03`. | [Тест перекрывающихся транзакций](evidence/raw/sr14-test/pytest.xml), [разбор условия записи](evidence/order-state.md). | Поздняя команда не меняет состояние заказа, если первая транзакция уже выполнила переход. |
| E-04 | SAST и секреты в доступной истории. | [Ruff](evidence/raw/sr14-test/ruff.json), [Gitleaks](evidence/raw/sr14-supply/gitleaks.json), [проверенные ссылки Git](evidence/raw/sr14-supply/refs.txt), [разбор совпадений F-01](findings-register.md#f-01-проверка-истории). | Ruff завершился без замечаний. Совпадения Gitleaks относятся к опубликованному идентификатору ключа подписи Python. |
| E-05 | Состав API и PostgreSQL. | [SCA](evidence/raw/sr14-supply/sca.json), [SBOM API](evidence/raw/sr14-supply/api-sbom.json), [SBOM PostgreSQL](evidence/raw/sr14-supply/db-sbom.json), [скан API](evidence/raw/sr14-supply/api-scan.json), [скан PostgreSQL](evidence/raw/sr14-supply/db-scan.json). | Проверены оба образа. Состав и результаты относятся к указанным Image ID и базе Trivy. |
| E-06 | Динамическая проверка публичных и защищённых маршрутов, F-02. | [ZAP](evidence/raw/sr14-test/zap.json), [проверка запуска](evidence/raw/sr14-test/smoke.json). | Обработано 18 штатных запросов, 12 из них с действующей сессией. Запись об отсутствии `nosniff` не появилась. |
| E-07 | Права процесса API и прикладной роли PostgreSQL, F-05. | [Права процесса и SQL-роли](evidence/raw/sr14-test/runtime.json), [сеть и сохранность ранее созданной записи](evidence/raw/sr14-test/deployment.json). | API запущен с UID 100, без Linux capabilities и административных прав в PostgreSQL. При переходе на отдельную роль сохранён ранее созданный товар. |

## Пробелы и проверка воспроизводимости

- Область включает локальный учебный запуск. При публикации в командном репозитории тот же набор проверок выполняется на SHA после слияния веток.
- Порядок запуска и повторной проверки приведён в [инструкции](code/README.md) и [workflow](.github/workflows/supply.yml).
- Основания пересмотра: изменение исходников, образов, зависимостей, прав или области развёртывания.
