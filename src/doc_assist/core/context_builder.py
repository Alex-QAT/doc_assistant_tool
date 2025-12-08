# Построение промпта
# c:\Gitlocal\doc_assist_tool\src\doc_assist\core\context_builder.py
from typing import Dict, List, Optional
from pathlib import Path
import re
from datetime import datetime

from ..models.project import ProjectAnalysis, ProjectConfig


class ContextBuilder:
    """Строит контекстные промпты для нейросети"""

    def __init__(self, analysis: ProjectAnalysis):
        self.analysis = analysis
        self.config = analysis.project

    def build_pre_analysis_prompt(self, task_description: str,
                                  max_files: int = 8,
                                  max_tokens: int = 30000) -> Dict:
        """
        Строит промпт для Pre-анализа (работы с нейросетью)

        Возвращает:
            {
                'prompt': str,          # Полный промпт
                'files_included': List[str],  # Какие файлы включены
                'estimated_tokens': int,      # Примерное количество токенов
                'context_strategy': str       # Использованная стратегия
            }
        """

        print(f"🧠 Строю контекст для задачи: {task_description[:50]}...")

        # 1. Определяем стратегию контекста
        strategy = self._determine_context_strategy(task_description)

        # 2. Выбираем релевантные файлы
        relevant_files = self._select_relevant_files(task_description, strategy, max_files)

        # 3. Читаем содержимое файлов (с умным обрезанием)
        files_content = self._read_files_with_smart_trimming(relevant_files, max_tokens)

        # 4. Строим промпт
        prompt = self._construct_prompt(task_description, files_content, strategy)

        # 5. Оцениваем токены
        estimated_tokens = self._estimate_tokens(prompt)

        return {
            'prompt': prompt,
            'files_included': list(files_content.keys()),
            'estimated_tokens': estimated_tokens,
            'context_strategy': strategy,
            'timestamp': datetime.now().isoformat(),
            'task': task_description
        }

    def _determine_context_strategy(self, task_description: str) -> str:
        """Определяет стратегию выбора контекста по задаче"""
        task_lower = task_description.lower()

        if any(word in task_lower for word in ['архитектур', 'структур', 'зависимост', 'диаграм']):
            return "architecture"
        elif any(word in task_lower for word in ['добавить', 'создать', 'новый', 'реализовать']):
            return "development"
        elif any(word in task_lower for word in ['исправить', 'баг', 'ошибк', 'дебаг', 'отлад']):
            return "debug"
        elif any(word in task_lower for word in ['рефакторинг', 'оптимиз', 'улучш', 'clean']):
            return "refactoring"
        elif any(word in task_lower for word in ['документ', 'readme', 'коммент', 'опис']):
            return "documentation"
        else:
            return "general"

    def _select_relevant_files(self, task_description: str, strategy: str, max_files: int) -> List[str]:
        """Выбирает релевантные файлы для задачи"""
        task_lower = task_description.lower()
        relevant_files = set()

        # 1. Добавляем файлы по ключевым словам из task_patterns
        for pattern_key, pattern_info in self.config.task_patterns.items():
            # Получаем ключевые слова (поддержка старого формата)
            if isinstance(pattern_info, dict):
                keywords = pattern_info.get('keywords', [pattern_key])
                files = pattern_info.get('files', [])
            else:
                # Старый формат (уже обработан в ProjectConfig, но для надёжности)
                keywords = [pattern_key]
                files = pattern_info if isinstance(pattern_info, list) else []

            # Проверяем все ключевые слова
            if any(keyword.lower() in task_lower for keyword in keywords):
                for file_pattern in files:
                    matched_files = self._find_files_by_pattern(file_pattern)
                    relevant_files.update(matched_files)

        # 2. Добавляем файлы по упоминаниям в задаче
        mentioned_files = self._extract_mentioned_files(task_description)
        relevant_files.update(mentioned_files)

        # 3. Добавляем ключевые файлы проекта (всегда)
        for key_file in self.config.key_files:
            full_path = self.config.root_path / key_file
            if full_path.exists():
                relevant_files.add(key_file)

        # 4. Стратегия-специфичные файлы
        strategy_files = self._get_strategy_files(strategy)
        relevant_files.update(strategy_files)

        # 5. Преобразуем в список и ограничиваем
        result = list(relevant_files)

        # Приоритизируем: сначала Python файлы, потом документация
        result.sort(key=lambda x: (0 if x.endswith('.py') else 1, x))

        return result[:max_files]

    def _find_files_by_pattern(self, pattern: str) -> List[str]:
        """Находит файлы по паттерну"""
        found_files = []

        # Если это конкретный файл
        if pattern in self.analysis.files:
            found_files.append(pattern)
        else:
            # Ищем по частичному совпадению
            for file_path in self.analysis.files.keys():
                if pattern in file_path:
                    found_files.append(file_path)

        return found_files

    def _extract_mentioned_files(self, task_description: str) -> List[str]:
        """Извлекает упомянутые файлы из описания задачи"""
        # Ищем паттерны типа "файл xxx.py", "в utils/xxx.py"
        patterns = [
            r'[\'"]([a-zA-Z0-9_/\\\-]+\.py)[\'"]',
            r'файл[е\s]+([a-zA-Z0-9_/\\\-]+\.\w+)',
            r'в\s+([a-zA-Z0-9_/\\\-]+\.\w+)',
            r'([a-zA-Z0-9_/\\\-]+/[\w\-]+\.py)'
        ]

        mentioned_files = []
        for pattern in patterns:
            matches = re.findall(pattern, task_description, re.IGNORECASE)
            for match in matches:
                # Пытаемся найти файл
                if match in self.analysis.files:
                    mentioned_files.append(match)
                else:
                    # Ищем по частичному совпадению
                    for file_path in self.analysis.files.keys():
                        if match in file_path or file_path.endswith(match):
                            mentioned_files.append(file_path)

        return mentioned_files

    def _get_strategy_files(self, strategy: str) -> List[str]:
        """Возвращает файлы для конкретной стратегии"""
        strategy_mapping = {
            "architecture": ["PROJECT_MAP.md", "README.md", "config/settings.py"],
            "development": ["tests/conftest.py", "conftest.py", "pytest.ini"],
            "debug": ["tests/conftest.py", "utils/database.py"],
            "refactoring": ["PROJECT_MAP.md"],  # Чтобы понимать архитектуру
            "documentation": ["README.md", "PROJECT_MAP.md"],
            "general": ["README.md", "PROJECT_MAP.md", "tests/conftest.py"]
        }

        return strategy_mapping.get(strategy, [])

    def _read_files_with_smart_trimming(self, file_paths: List[str], max_tokens: int) -> Dict[str, str]:
        """Читает файлы с умным обрезанием для умещения в лимит токенов"""
        files_content = {}
        total_estimated_tokens = 0

        for file_path in file_paths:
            if file_path not in self.analysis.files:
                continue

            file_info = self.analysis.files[file_path]
            full_path = self.config.root_path / file_path

            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Умное обрезание в зависимости от типа файла
                trimmed_content = self._smart_trim_content(content, file_path)

                # Оцениваем токены для этого файла
                file_tokens = self._estimate_tokens(trimmed_content)

                # Проверяем, влезаем ли в лимит
                if total_estimated_tokens + file_tokens > max_tokens * 0.9:  # 90% лимита
                    print(f"⚠️  Достигнут лимит токенов, пропускаем: {file_path}")
                    continue

                files_content[file_path] = trimmed_content
                total_estimated_tokens += file_tokens

            except Exception as e:
                print(f"⚠️  Ошибка чтения файла {file_path}: {e}")
                files_content[file_path] = f"# Ошибка чтения файла: {e}"

        return files_content

    def _smart_trim_content(self, content: str, file_path: str) -> str:
        """Умное обрезание содержимого файла"""
        # Для документации - оставляем всё
        if file_path.endswith('.md'):
            if len(content) > 5000:
                return content[:2500] + "\n\n... [документация сокращена] ...\n\n" + content[-2500:]
            return content

        # Для Python файлов
        lines = content.split('\n')

        if len(lines) <= 150:  # Маленькие файлы не обрезаем
            return content

        # Для больших файлов оставляем начало и конец
        # Особенно важны: импорты, классы, основные функции
        important_parts = []

        # Берем первые 50 строк (обычно импорты и начало)
        important_parts.extend(lines[:50])

        # Ищем ключевые секции
        key_sections = []
        current_section = []
        in_class_or_function = False

        for i, line in enumerate(lines[50:], 50):
            line_stripped = line.strip()

            # Начало класса или функции
            if line_stripped.startswith('class ') or line_stripped.startswith('def '):
                if current_section:
                    key_sections.append('\n'.join(current_section))
                    current_section = []
                in_class_or_function = True

            if in_class_or_function:
                current_section.append(line)

                # Конец функции/класса (пустая строка или отступ)
                if line_stripped == '' and len(current_section) > 5:
                    key_sections.append('\n'.join(current_section))
                    current_section = []
                    in_class_or_function = False

        if current_section:
            key_sections.append('\n'.join(current_section))

        # Берем несколько ключевых секций
        if key_sections:
            selected_sections = key_sections[:3]  # Первые 3 важные секции
            middle_content = '\n\n'.join(selected_sections)
        else:
            middle_content = ""

        # Берем последние 50 строк
        end_lines = lines[-50:] if len(lines) > 100 else []

        # Собираем всё вместе
        result_parts = []
        if important_parts:
            result_parts.append('\n'.join(important_parts))

        if middle_content:
            result_parts.append("\n# ... [важные секции] ...\n")
            result_parts.append(middle_content)

        if end_lines:
            result_parts.append("\n# ... [конец файла] ...\n")
            result_parts.append('\n'.join(end_lines))

        if not result_parts:
            return content[:2000] + "\n\n... [содержимое сокращено] ..."

        return '\n'.join(result_parts)

    def _extract_relevant_sections_from_map(self, task_description: str) -> str:
        """Извлекает РЕЛЕВАНТНЫЕ разделы из PROJECT_MAP.md на основе задачи"""
        project_map_path = self.config.root_path / "PROJECT_MAP.md"

        if not project_map_path.exists():
            return ""

        task_lower = task_description.lower()

        # Интеллектуальный мэппинг на основе зависимостей проекта
        intelligent_mapping = {
            # HSM: зависит от настроек, конфигов, service_manager
            ('hsm', 'cryptopro', 'hsm100', 'service_manager', 'рестарт', 'restart'):
                ["КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ", "ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ"],

            # SN файлы: зависит от file_helpers, file_types, license_config
            ('sn', 'серийн', 'serial', 'file_helpers', 'file_generators'):
                ["ПОТОК ДАННЫХ", "КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ", "ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ"],

            # TMK файлы: зависит от file_helpers, file_types, hsm_config
            ('tmk', 'terminal', 'keyblock', 'variant', '3des', 'aes'):
                ["ПОТОК ДАННЫХ", "КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ", "ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ"],

            # KSR файлы: зависит от file_types, ksr_upload_page
            ('ksr', 'key status', 'status report', 'отчёт'):
                ["ПОТОК ДАННЫХ", "ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ"],

            # ZMK: зависит от hsm_config, zmk_page
            ('zmk', 'zone master', 'master key', 'key_var', 'key_kb'):
                ["ПОТОК ДАННЫХ", "КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ"],

            # Конфигурация: зависит от settings, hsm_config, license_config
            ('конфиг', 'config', 'settings', 'настройк', 'лиценз', 'license_config'):
                ["КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ", "СВЯЗИ СУЩНОСТЕЙ ВНУТРИ ПРОЕКТА"],

            # Файловые операции: зависит от file_helpers, file_types, file_generators
            ('файл', 'file', 'upload', 'загрузк', 'генерац', 'generate'):
                ["ПОТОК ДАННЫХ", "КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ"],

            # База данных: зависит от database, conftest
            ('баз', 'database', 'db', 'sql', 'запрос', 'таблиц', 'очистк', 'clean'):
                ["СВЯЗИ СУЩНОСТЕЙ ВНУТРИ ПРОЕКТА", "ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ"],

            # Аутентификация: зависит от login_page
            ('авториз', 'auth', 'login', 'логин', 'password', 'пароль'):
                ["СВЯЗИ СУЩНОСТЕЙ ВНУТРИ ПРОЕКТА", "ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ"],

            # Тестирование: зависит от conftest, всех тестовых модулей
            ('тест', 'test', 'pytest', 'фикстур', 'fixture', 'маркер', 'parametrize'):
                ["ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ", "ПОТОК ДАННЫХ"],

            # UI/Страницы: зависит от всех page объектов
            ('ui', 'страниц', 'page', 'playwright', 'локатор', 'элемент', 'кнопк', 'button'):
                ["СВЯЗИ СУЩНОСТЕЙ ВНУТРИ ПРОЕКТА"],

            # Архитектура: всё
            ('архитектур', 'architecture', 'структур', 'design', 'рефакторинг',
             'оптимиз', 'optimize', 'паттерн', 'pattern'):
                ["СВЯЗИ СУЩНОСТЕЙ ВНУТРИ ПРОЕКТА", "КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ",
                 "ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ", "ПОТОК ДАННЫХ"],
        }

        # Также добавляем мэппинг по конкретным файлам из зависимостей
        file_based_mapping = {
            'utils/file_helpers.py': ["ПОТОК ДАННЫХ", "КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ"],
            'utils/file_types.py': ["ПОТОК ДАННЫХ", "КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ"],
            'utils/database.py': ["СВЯЗИ СУЩНОСТЕЙ ВНУТРИ ПРОЕКТА", "ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ"],
            'config/settings.py': ["КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ"],
            'config/hsm_config.py': ["КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ"],
            'tests/conftest.py': ["ЗАВИСИМОСТИ МЕЖДУ ФИКСТУРАМИ"],
            'utils/license_config.py': ["КОНФИГУРАЦИОННАЯ ИЕРАРХИЯ"],
        }

        # Собираем релевантные разделы
        relevant_sections = []

        # 1. Проверяем по ключевым словам
        for word_list, sections in intelligent_mapping.items():
            if any(word in task_lower for word in word_list):
                relevant_sections.extend(sections)

        # 2. Проверяем по упоминаниям файлов
        for file_pattern, sections in file_based_mapping.items():
            if file_pattern in task_lower:
                relevant_sections.extend(sections)

        # 3. Убираем дубликаты, сохраняя порядок (первые добавленные - важнее)
        seen = set()
        unique_sections = []
        for section in relevant_sections:
            if section not in seen:
                seen.add(section)
                unique_sections.append(section)

        relevant_sections = unique_sections

        # 4. Если ничего не найдено - архитектурный контекст
        if not relevant_sections:
            relevant_sections = ["СВЯЗИ СУЩНОСТЕЙ ВНУТРИ ПРОЕКТА"]

        try:
            with open(project_map_path, 'r', encoding='utf-8') as f:
                content = f.read()

            extracted_sections = []
            lines = content.split('\n')

            for section_title in relevant_sections:
                in_section = False
                section_lines = []

                for i, line in enumerate(lines):
                    # ИЩЕМ начало раздела - убираем эмодзи и символы
                    cleaned_line = line.strip().replace('🔗', '').replace('🔄', '').replace('📊', '').strip()

                    # Проверяем содержит ли очищенная строка наш заголовок
                    if section_title in cleaned_line:
                        in_section = True
                        section_lines.append(line)  # Добавляем оригинальную строку
                        continue

                    if in_section:
                        # Заканчиваем при новом основном заголовке
                        if line.startswith('# ') and section_title not in cleaned_line:
                            break

                        section_lines.append(line)

                        # Ограничиваем длину
                        if len(section_lines) > 114:
                            section_lines.append("...")
                            break

                if section_lines:
                    extracted_sections.append('\n'.join(section_lines))

            if extracted_sections:
                return "\n\n".join(extracted_sections)

            return ""

        except Exception as e:
            print(f"⚠️ Ошибка извлечения разделов: {e}")
            return ""

    def _construct_prompt(self, task_description: str, files_content: Dict[str, str],
                          strategy: str) -> str:
        """Строит финальный промпт"""

        prompt_parts = []

        # 1. Заголовок и мета-информация
        prompt_parts.append(f"# 🎯 CONTEXT FOR TASK: {self.config.name}")
        prompt_parts.append(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        prompt_parts.append(f"# Strategy: {strategy}")
        prompt_parts.append("=" * 60)

        # 2. Краткое описание проекта
        prompt_parts.append("## 📋 PROJECT OVERVIEW")
        prompt_parts.append(f"**Name:** {self.config.name}")
        prompt_parts.append(f"**Description:** {self.config.description}")
        prompt_parts.append(f"**Total files:** {self.analysis.total_files}")
        prompt_parts.append(f"**Total lines:** {self.analysis.total_lines}")

        if self.analysis.readme_summary:
            prompt_parts.append(f"\n**README Summary:**\n{self.analysis.readme_summary}")

        # if self.analysis.project_map_summary:
        #     prompt_parts.append(f"\n**Architecture Summary:**\n{self.analysis.project_map_summary}")

        key_sections = self._extract_relevant_sections_from_map(task_description)
        if key_sections:
            prompt_parts.append("\n## 📋 КЛЮЧЕВЫЕ РАЗДЕЛЫ ИЗ PROJECT_MAP.md")
            prompt_parts.append(key_sections)
            prompt_parts.append("")

        prompt_parts.append("\n" + "=" * 60)

        # 3. Задача
        prompt_parts.append("## 🎯 TASK DESCRIPTION")
        prompt_parts.append(task_description)
        prompt_parts.append("\n" + "=" * 60)

        # 4. Релевантные файлы
        prompt_parts.append("## 📄 RELEVANT FILES")
        prompt_parts.append(f"*Showing {len(files_content)} most relevant files*")

        for i, (file_path, content) in enumerate(files_content.items(), 1):
            prompt_parts.append(f"\n{'=' * 50}")
            prompt_parts.append(f"FILE {i}: {file_path}")
            prompt_parts.append(f"{'=' * 50}")
            prompt_parts.append(content)

        prompt_parts.append("\n" + "=" * 60)

        # 5. Инструкция для нейросети (зависит от стратегии)
        prompt_parts.append("## 💡 INSTRUCTIONS FOR AI ASSISTANT")

        instructions = {
            "architecture": """
            1. Analyze the project architecture based on the provided files
            2. Identify dependencies and relationships between components
            3. Suggest improvements to the architecture if needed
            4. Create or update architectural diagrams/documentation
            """,
            "development": """
            1. Understand the task requirements
            2. Analyze existing code patterns and conventions
            3. Propose a solution that fits the current architecture
            4. Provide complete, working code with proper error handling
            5. Include necessary tests and documentation
            """,
            "debug": """
            1. Analyze the problem description
            2. Examine relevant code sections for potential issues
            3. Suggest specific fixes with explanations
            4. Provide corrected code snippets
            5. Suggest preventive measures
            """,
            "refactoring": """
            1. Analyze current code structure
            2. Identify areas for improvement (DRY, SOLID, performance)
            3. Suggest refactoring steps
            4. Provide before/after code examples
            5. Ensure backward compatibility
            """,
            "documentation": """
            1. Review existing documentation
            2. Identify gaps or outdated information
            3. Suggest documentation improvements
            4. Provide specific text for documentation updates
            5. Maintain consistent style and tone
            """,
            "general": """
            1. Analyze the task in context of the project
            2. Consider existing patterns and conventions
            3. Provide practical, implementable solutions
            4. Include code examples when relevant
            5. Suggest next steps if task is complex
            """
        }

        prompt_parts.append(instructions.get(strategy, instructions["general"]))

        # 6. Дополнительные указания
        prompt_parts.append("\n## 📝 ADDITIONAL GUIDELINES")
        prompt_parts.append("""
        - Use existing code patterns and conventions
        - Consider project-specific requirements (2 licenses, 2 HSM types)
        - Prefer database checks over UI assertions where applicable
        - Maintain compatibility with existing fixtures and Page Objects
        - If you need more context, ask for specific files
        - Provide complete, runnable code when applicable
        """)

        # 7. Формат ответа
        prompt_parts.append("\n## 📋 EXPECTED RESPONSE FORMAT")
        prompt_parts.append("""
        Your response should include:
        1. Analysis of the task in project context
        2. Proposed solution with explanation
        3. Specific code changes (if applicable)
        4. Any additional recommendations
        5. Questions if something is unclear
        6. Please answer in Russian. (The comments in the program code are also in Russian)
        """)

        return '\n'.join(prompt_parts)

    def _estimate_tokens(self, text: str) -> int:
        """Оценивает количество токенов в тексте"""
        # Примерная оценка: 1 токен ≈ 4 символа для английского
        # Для смешанного рус/англ ≈ 1 токен ≈ 3.5 символа
        return len(text) // 3.5