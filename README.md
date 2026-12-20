# Генератор сценариев коротких видео по книгам

Выберите книгу в формате EPUB и задайте тему видео. Сервис FastAPI найдет подходящие фрагменты в SQLite и передаст их локальной модели Qwen через Ollama. Модель подготовит черновик сценария для блогера (вариант А).

## Установка и проверка

Из корня проекта создайте окружение Python 3.13.

| Терминал | Создание | Активация |
|---|---|---|
| Windows, PowerShell 7.3+ | `py -3.13 -m venv .local/service` | `.\.local\service\Scripts\Activate.ps1` |
| macOS и Linux, Bash или Zsh | `python3.13 -m venv .local/service` | `source .local/service/bin/activate` |

На Windows проект должен работать, но полный запуск не проверялся. В PowerShell выполните `$env:PYTHONUTF8 = "1"` в каждом терминале для вывода русского текста.

Тесты и проверка сохраненных оценок работают без книги и Ollama.

```
python -m pip install -r requirements-service.txt
python -m unittest discover -s tests
python -m pipeline.release v6 --output .local/release.json
```

## Запуск генератора

Запустите Ollama и один раз скачайте модель (около 5,3 ГБ).

```
ollama pull qwen3:8b
```

Положите книгу в `books/` и укажите ее имя при запуске.

```
python service.py --book "books/book.epub"
```

Книга "Невидимые женщины", с которой проводились эксперименты, уже лежит в указанно папке (`invisible_women.epub`), можно использовать сразу ее. Сервис подготовит индекс автоматически. Если книга не менялась, он использует готовый индекс. Для смены книги остановите сервис через Ctrl+C и укажите другой путь в `--book`. [Ручная подготовка индекса](eval/reproduce.md#индекс).

Откройте [API](http://127.0.0.1:8000/docs) и задайте тему через `POST /ask`, например `{"topic":"Как автор объясняет разницу в оплате труда?"}`. Выберите тему, которую автор разбирает в вашей книге.

## Проверка качества

Генератор тестировали на книге Кэролайн Криадо Перес "Невидимые женщины"  (`books/invisible_women.epub`). На [восьми примерах](eval/cases.csv) версия v1 набрала 1,5 из 8, а v6 получила **7 из 8**. На этих же примерах подбирали инструкции для модели. [Ответы v6](artifacts/v6.json), [оценки](artifacts/v6-grades.json), [паспорт проекта](project_passport.md).

Для повторения эксперимента запустите сервис с этой книгой. Активируйте то же окружение во втором терминале и сохраните ответы в новый файл.

```
python pipeline/evaluate.py .local/runs/v6.json
```

## Выбор версии

По умолчанию запускается v6. Для переключения остановите сервис через Ctrl+C и укажите `--version` от `v1` до `v6`. Флаг имеет приоритет над переменной окружения `PROMPT_VERSION`.

```bash
python service.py --book "books/book.epub" --version v4
```

Проверьте выбранную версию через `GET /version`. Для сравнения повторите команду оценки выше, заменив имя выходного файла на `v4.json`. Оцените ответы по [рубрике](eval/rubric.md).

Журнал сервиса показывает ID запроса, версию, статус и время обработки. Тексты запросов и книг в журнал не записываются.

## Docker

Остановите локальный сервис. После подготовки индекса запустите контейнер с Ollama на хосте. Команды для Docker Desktop на Windows (Linux containers), macOS и Linux приведены ниже.

```bash
docker build -t book-scripts:local .
docker run --rm -p 127.0.0.1:8000:8000 -v "${PWD}/.local:/app/.local:ro" -e OLLAMA_HOST=http://host.docker.internal:11434 -e PROMPT_VERSION=v6 book-scripts:local
```

Для обычного Docker Engine на Linux замените команду запуска контейнера следующей. Она использует сеть хоста и локальную Ollama.

```bash
docker run --rm --network host -v "${PWD}/.local:/app/.local:ro" book-scripts:local uvicorn service:app --host 127.0.0.1 --port 8000
```

После запуска проверьте [статус](http://127.0.0.1:8000/health), [версию](http://127.0.0.1:8000/version) и повторите запрос к `/ask` через [API](http://127.0.0.1:8000/docs).

[GitHub Actions](https://github.com/lyubaaava-mu/booktok-scripts-mllifecycle/actions) запускает тесты и проверку выпуска при каждом push и pull request. [MLflow, Airflow, диагностика и откат](eval/reproduce.md).
