# Проверка проекта после клонирования

Склонируйте репозиторий командой `git clone https://github.com/lyubaaava-mu/booktok-scripts-mllifecycle.git`, перейдите в `booktok-scripts-mllifecycle`. Установка, тесты и подготовка книги описаны в [README](../README.md). На Windows используйте PowerShell 7.3+ с обычной передачей аргументов, на macOS и Linux используйте Bash или Zsh.

## Индекс

Для раздельной проверки этапов выполните `python pipeline/prepare.py "books/book.epub"`. Команда выведет путь к файлу JSONL. Подставьте этот путь вместо `FILE` в команду `python pipeline/search.py --index "FILE"`. Запуск `python service.py` без флага книги использует текущий индекс.

## MLflow

В новом терминале повторите создание и активацию окружения из README, заменив `service` на `tracking`. Из корня проекта выполните

```bash
python -m pip install -r requirements-tracking.txt
python -m pipeline.track v1
python -m pipeline.track v2
python -m pipeline.track v3
python -m pipeline.track v4
python -m pipeline.track v5
python -m pipeline.track v6
```

`pipeline.track` записывает в MLflow сохраненные ответы и оценки выбранной версии и регистрирует ее промпт. База находится в `.local/mlflow.db`.

Чтобы записать трассу контрольного запроса, запустите сервис и выполните в окружении tracking команду `python -m pipeline.observe --url http://127.0.0.1:8000`.

## Airflow

DAG использует сохраненные ответы, потому что оценка сценариев выполняется человеком. Шаг prepare сверяет вопросы и контрольные суммы, evaluate считает метрику, validate проверяет порог, publish атомарно записывает JSON с версией для запуска. Части обработки текста и получения новых ответов описаны в README. Запустите Docker с Linux-контейнерами. Дождитесь окончания миграции базы в логах контейнера перед первым тестом. Проверка v1 должна завершиться блокировкой.

```bash
python -c "from pathlib import Path; Path('.local/release').mkdir(parents=True, exist_ok=True)"
docker run -d --name book-release-lab -v "${PWD}:/work:ro" -v "${PWD}/.local/release:/release" -e AIRFLOW__CORE__DAGS_FOLDER=/work/dags -e AIRFLOW__CORE__LOAD_EXAMPLES=False -e BOOK_RELEASE_FILE=/release/current.json --entrypoint bash apache/airflow:2.10.5-python3.11 -c 'airflow db migrate && sleep infinity'
docker exec book-release-lab airflow dags test -c '{"version":"v1"}' book_release 2026-12-10
docker exec book-release-lab airflow dags test -c '{"version":"v6"}' book_release 2026-12-11
docker exec book-release-lab airflow dags test -c '{"version":"v6"}' book_release 2026-12-12
```

Для диагностики смотрите задачу validate и баллы в artifacts/*-grades.json. После успешного выпуска откройте `.local/release/current.json` и передайте значение поля `version` в окружении сервиса, например `python service.py --version v6`. Для удаления тестового контейнера выполните `docker rm -f book-release-lab`.

## Эксплуатация

В терминале сервиса найдите запрос по заголовку `X-Request-ID`. Журнал содержит версию, статус и время обработки. Не передавайте персональные данные в теме видео.

- При ошибке 422 проверьте, что тема содержит от 1 до 1000 символов и состоит не только из пробелов.
- При ошибке 503 проверьте, что Ollama запущена и `ollama list` показывает `qwen3:8b`.
- Если блогер сообщает о выдуманном факте, запросите ID и спорную фразу, сверьте ее с книгой и повторите проверку. Результат ниже 7 из 8 или выдуманный опрос в шестом случае блокирует выпуск.

Для проверки отката остановите контейнер, в команде запуска того же образа задайте `-e PROMPT_VERSION=v5` перед `book-scripts:local`. Проверьте `/health`, `/version` и повторите запрос к `/ask`. Верните v6 тем же способом. Версия v5 набрала 6,5 из 8 и подходит только для проверки переключения.
