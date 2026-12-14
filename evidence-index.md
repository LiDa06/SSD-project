# Индекс свидетельств

## Рассматриваемый кандидат

- Кандидат: тег `ek3`, [`39e5102ab8a6540ada7b4f9af08fdd78166a453a`](https://github.com/LiDa06/SSD-project/commit/39e5102ab8a6540ada7b4f9af08fdd78166a453a).
- Стенд SR14: локальная сеть Compose, API на `127.0.0.1:8000`, PostgreSQL 16.16 и синтетические записи. [Параметры контейнеров](evidence/raw/sr14-test/deployment.json). Скан-отчёты и запись стенда содержат одни и те же Image ID.
- Проверки от 12 декабря: [проверка workflow до и после](evidence/raw/review-2026-12-12/actionlint.json), [JUnit PostgreSQL](evidence/raw/review-2026-12-12/pytest-postgresql.xml) и [Linux/SQLite](evidence/raw/review-2026-12-12/pytest-sqlite.xml). Новые отчёты не заменяют исторические файлы.
- Сводный реестр: [Findings & Decisions](findings-register.md).
- Решение о выпуске: [текущее состояние условий](release-decision.md).
- [Повышенный уровень ЕК3](evidence/additional-analysis.md). В E-08 проверили, какие права остаются у пользователя после смены роли (§ 5.2). Для F-05 сравнили два варианта подключения API к PostgreSQL (§ 5.3). Результаты проверки прав приведены в E-07.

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
| E-08 | Полнота негативных сценариев `SR-04`, `SR-06`, `SR-08` и утверждения `D-01` о смене роли. | [Новые HTTP-проверки](code/tests/test_security_evidence.py), [оба порядка конкурентных команд](code/tests/test_order_state.py), [35 тестов PostgreSQL](evidence/raw/review-2026-12-12/pytest-postgresql.xml). | Все 35 тестов прошли на PostgreSQL 16.16; отдельно на SQLite прошли 33, два конкурентных случая пропущены. Успех пассивного DAST сам по себе не подтверждает отзыв прав действующего токена. |
| E-09 | Воспроизводимость CI, `F-06`. | [Исходный статус Actions](evidence/raw/review-2026-12-12/github-actions.json), [actionlint](evidence/raw/review-2026-12-12/actionlint.json), [Bash](evidence/raw/review-2026-12-12/bash-syntax.json), [исправленный workflow](.github/workflows/supply.yml). | Исходный supply отклонялся до jobs. После исправления [Release checks №39](https://github.com/LiDa06/SSD-project/actions/runs/49357473494) прошёл на `39e5102`. |

## Пробелы и проверка воспроизводимости

- Строки E-01 по E-07 относятся к SR14. В том прогоне было 26 тестов. В [сборке №39 по тегу ek3](https://github.com/LiDa06/SSD-project/actions/runs/49357473494) прошли 35 тестов и 18 запросов через ZAP. ID образов и отчёты этой сборки сохранены в архиве `release-39e5102ab8a6540ada7b4f9af08fdd78166a453a`.
- Порядок запуска и повторной проверки приведён в [инструкции](code/README.md) и [workflow](.github/workflows/supply.yml).
- Цепочки по рекомендуемым формам: [свойства и исправления](defect-evidence-chain.md), [автоматизированные проверки](automated-verification-chain.md).
- Основания пересмотра: изменение исходников, образов, зависимостей, прав или области развёртывания.
