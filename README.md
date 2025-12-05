c:\Gitlocal\doc_assist_tool\
├── 📁 src/
│   └── doc_assist/
│       ├── __init__.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── analyzer.py          # Анализ проекта
│       │   ├── context_builder.py   # Построение промпта
│       │   ├── doc_updater.py       # Обновление документации
│       │   └── change_tracker.py    # Отслеживание изменений
│       ├── models/
│       │   ├── __init__.py
│       │   ├── project.py           # Модель проекта
│       │   ├── file_info.py         # Информация о файлах
│       │   └── task.py              # Модель задачи
│       ├── utils/
│       │   ├── __init__.py
│       │   ├── file_utils.py        # Работа с файлами
│       │   ├── git_utils.py         # Работа с git
│       │   ├── token_counter.py     # Подсчет токенов
│       │   └── formatter.py         # Форматирование вывода
│       └── cli/
│           ├── __init__.py
│           ├── commands.py          # CLI команды
│           └── interface.py         # Интерфейс
├── 📁 templates/                    # Шаблоны документов
│   ├── readme_template.md
│   ├── project_map_template.md
│   └── prompt_template.md
├── 📁 config/                       # Конфигурации
│   ├── default.yaml
│   └── kdh_project.yaml            # Специфичная для KDH проекта
├── 📁 tests/                        # Тесты инструмента
├── 📄 pyproject.toml               # Конфигурация пакета
├── 📄 requirements.txt              # Зависимости
├── 📄 README.md                     # Документация инструмента
├── 📄 setup.py                      # Установка (альтернатива)
└── 📄 run.py                        # Точка входа для разработки

# 🧠 DocAssist Tool

Интеллектуальный ассистент документации проектов для KDH Autotest и других Python проектов.

## Возможности

- **Pre-анализ**: Строит контекстные промпты для нейросетей
- **Post-анализ**: Обновляет документацию после изменений
- **Умный выбор файлов**: Выбирает релевантные файлы на основе задачи
- **Оптимизация токенов**: Остается в пределах лимита контекста LLM
- **Понимание проекта**: Анализирует структуру и паттерны проекта

## Установка

### Из исходников:
```bash
cd c:\Gitlocal\doc_assist_tool
pip install -e .

## Для разработки:
bash
pip install -e ".[dev]"

Использование
Pre-анализ (для работы с нейросетью):
bash
# Базовое использование
doc-assist pre "Добавить валидацию SN файлов"

# Скопировать в буфер обмена
doc-assist pre "Исправить баг загрузки TMK" --copy

# Сохранить в файл
doc-assist pre "Рефакторинг модуля базы данных" --output context.txt

Post-анализ (обновление документации):
bash
doc-assist post --commit "Добавлена новая фича" --version 1.2.0

Анализ проекта:
bash
doc-assist analyze --config ./config/kdh_project.yaml

Конфигурация
Отредактируйте config/kdh_project.yaml для настройки:
Пути и структура проекта
Ключевые файлы (всегда включать)
Паттерны задач для выбора файлов
Паттерны исключения

Структура проекта
text
doc_assist_tool/
├── src/doc_assist/          # Основной пакет
├── config/                  # Конфигурационные файлы
├── tests/                   # Тесты
└── templates/               # Шаблоны документации

Разработка
bash
# Установить в режиме разработки
pip install -e .

# Запустить тесты
pytest tests/

# Проверить код
flake8 src/