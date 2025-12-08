# Анализатор проектов
# c:\Gitlocal\doc_assist_tool\src\doc_assist\core\analyzer.py
import ast
import hashlib
from pathlib import Path
from typing import Dict, List, Set, Tuple
import os
import fnmatch
from typing import Optional

from ..models.project import ProjectConfig, ProjectAnalysis, FileInfo


class ProjectAnalyzer:
    """Анализирует структуру проекта и зависимости"""

    def __init__(self, config: ProjectConfig):
        self.config = config
        self.analysis = ProjectAnalysis(project=config)

    def analyze(self) -> ProjectAnalysis:
        """Выполняет полный анализ проекта"""
        print(f"🔍 Анализирую проект: {self.config.name}")

        # 1. Собираем все файлы
        self._collect_files()

        # 2. Анализируем каждый файл
        for file_info in self.analysis.files.values():
            self._analyze_file(file_info)

        # 3. Строим граф зависимостей
        self._build_dependency_graph()

        # 4. Анализируем документацию
        self._analyze_documentation()

        # 5. Собираем статистику
        self._collect_statistics()

        print(f"✅ Анализ завершен: {self.analysis.total_files} файлов, {self.analysis.total_lines} строк")
        return self.analysis

    def _collect_files(self):
        """Собирает все файлы проекта"""
        for source_dir in self.config.source_dirs:
            dir_path = self.config.root_path / source_dir
            if dir_path.exists():
                self._walk_directory(dir_path)

        # Добавляем ключевые файлы из корня
        for key_file in self.config.key_files:
            file_path = self.config.root_path / key_file
            if file_path.exists() and file_path.is_file():
                self._add_file_info(file_path)

    def _walk_directory(self, directory: Path):
        """Рекурсивно обходит директорию"""
        for item in directory.iterdir():
            if self._should_exclude(item):
                continue

            if item.is_file():
                self._add_file_info(item)
            elif item.is_dir():
                self._walk_directory(item)

    def _should_exclude(self, path: Path) -> bool:
        """Проверяет, нужно ли исключить путь"""
        path_str = str(path)

        # Проверяем паттерны исключения
        for pattern in self.config.exclude_patterns:
            if pattern.startswith('*'):
                if path_str.endswith(pattern[1:]):
                    return True
            elif pattern in path_str:
                return True

        return False

    def _add_file_info(self, file_path: Path):
        """Добавляет информацию о файле"""
        try:
            rel_path = file_path.relative_to(self.config.root_path)
            relative_path_str = str(rel_path).replace('\\', '/')

            # Получаем размер и количество строк
            size = file_path.stat().st_size
            lines = 0

            if file_path.suffix in ['.py', '.md', '.txt', '.yaml', '.yml', '.json']:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        lines = len(f.readlines())
                except:
                    lines = 0

            # Определяем язык
            language = self._get_language(file_path)

            # Вычисляем хэш
            file_hash = self._calculate_file_hash(file_path)

            file_info = FileInfo(
                path=file_path,
                relative_path=relative_path_str,
                size=size,
                lines=lines,
                language=language,
                hash=file_hash
            )

            self.analysis.files[relative_path_str] = file_info

        except Exception as e:
            print(f"⚠️ Ошибка при анализе файла {file_path}: {e}")

    def _analyze_file(self, file_info: FileInfo):
        """Анализирует содержимое файла"""
        if file_info.path.suffix != '.py':
            return

        try:
            with open(file_info.path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)

            # Извлекаем функции и классы
            functions = []
            classes = []

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)

            file_info.functions = functions
            file_info.classes = classes

            # Анализируем импорты
            imports = self._extract_imports(tree, file_info.path)
            file_info.dependencies = imports

        except Exception as e:
            print(f"⚠️ Ошибка при анализе Python файла {file_info.path}: {e}")

    # В методе _extract_imports заменяем на:
    def _extract_imports(self, tree: ast.AST, file_path: Path) -> List[str]:
        """Извлекает импорты из Python файла и преобразует в пути проекта"""
        imports = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.name
                    # Пытаемся найти файл в проекте
                    project_file = self._resolve_import_to_project_file(module_name, file_path)
                    if project_file:
                        imports.append(project_file)

            elif isinstance(node, ast.ImportFrom):
                module_name = node.module
                if module_name:
                    # Для относительных импортов
                    if node.level > 0:
                        project_file = self._resolve_relative_import(module_name, node.level, file_path)
                    else:
                        project_file = self._resolve_import_to_project_file(module_name, file_path)

                    if project_file:
                        imports.append(project_file)

        return list(set(imports))  # Убираем дубликаты

    def _resolve_import_to_project_file(self, module_name: str, current_file: Path) -> Optional[str]:
        """Преобразует имя модуля в путь к файлу в проекте"""
        # Пытаемся найти файл в проекте
        possible_paths = [
            # Прямой путь к файлу .py
            f"{module_name.replace('.', '/')}.py",
            # Пакет с __init__.py
            f"{module_name.replace('.', '/')}/__init__.py",
            # Частичные совпадения
            f"*/{module_name.split('.')[-1]}.py" if '.' in module_name else None,
        ]

        for pattern in possible_paths:
            if not pattern:
                continue

            # Ищем файлы в проекте
            for file_path_str in self.analysis.files.keys():
                if fnmatch.fnmatch(file_path_str, pattern):
                    return file_path_str

        return None

    def _resolve_relative_import(self, module_name: str, level: int, current_file: Path) -> Optional[str]:
        """Преобразует относительный импорт в путь к файлу"""
        # Получаем текущую директорию
        current_dir = current_file.parent

        # Поднимаемся на уровень вверх
        for _ in range(level - 1):
            current_dir = current_dir.parent

        # Строим путь к модулю
        if module_name:
            target_path = current_dir / module_name.replace('.', '/')
        else:
            target_path = current_dir

        # Пробуем разные расширения
        possible_files = [
            target_path.with_suffix('.py'),
            target_path / '__init__.py',
        ]

        # Проверяем каждый возможный файл
        for possible_file in possible_files:
            try:
                # Получаем относительный путь от корня проекта
                rel_path = possible_file.relative_to(self.config.root_path)
                rel_path_str = str(rel_path).replace('\\', '/')

                # Проверяем существует ли такой файл в анализе
                if rel_path_str in self.analysis.files:
                    return rel_path_str
            except (ValueError, AttributeError):
                continue

        return None

    def _build_dependency_graph(self):
        """Строит граф зависимостей между файлами"""
        for file_info in self.analysis.files.values():
            if file_info.dependencies:
                self.analysis.dependencies_graph[file_info.relative_path] = file_info.dependencies

    def _analyze_documentation(self):
        """Анализирует документацию проекта"""
        readme_path = self.config.root_path / 'README.md'
        project_map_path = self.config.root_path / 'PROJECT_MAP.md'

        if readme_path.exists():
            with open(readme_path, 'r', encoding='utf-8') as f:
                content = f.read()
                # Извлекаем первые 500 символов как summary
                self.analysis.readme_summary = content[:500] + "..." if len(content) > 500 else content

        if project_map_path.exists():
            with open(project_map_path, 'r', encoding='utf-8') as f:
                content = f.read()
                # Извлекаем ключевую информацию
                self.analysis.project_map_summary = self._extract_key_info_from_map(content)

    def _extract_key_info_from_map(self, content: str) -> str:
        """Извлекает ключевую информацию из PROJECT_MAP.md"""
        lines = content.split('\n')
        key_sections = []
        current_section = []
        in_section = False

        for line in lines:
            if any(marker in line for marker in
                   ['СТРУКТУРА ПРОЕКТА', 'СВЯЗИ СУЩНОСТЕЙ', 'ПОТОК ДАННЫХ', 'РЕАЛИЗОВАНО']):
                if current_section:
                    key_sections.append('\n'.join(current_section))
                    current_section = []
                in_section = True

            if in_section:
                current_section.append(line)
                if len(current_section) > 30:  # Ограничиваем размер секции
                    current_section.append("...")
                    in_section = False

        if current_section:
            key_sections.append('\n'.join(current_section))

        return '\n\n'.join(key_sections[:3])  # Берем 3 ключевые секции

    def _collect_statistics(self):
        """Собирает статистику проекта"""
        stats = {
            'total_files': self.analysis.total_files,
            'total_lines': self.analysis.total_lines,
            'python_files': sum(1 for f in self.analysis.files.values() if f.path.suffix == '.py'),
            'test_files': sum(
                1 for f in self.analysis.files.values() if 'test' in f.relative_path and f.path.suffix == '.py'),
            'page_objects': sum(1 for f in self.analysis.files.values() if 'pages/' in f.relative_path),
            'source_dirs': len(self.config.source_dirs),
            'dependencies_count': sum(len(deps) for deps in self.analysis.dependencies_graph.values())
        }

        self.analysis.stats = stats

    def _get_language(self, file_path: Path) -> str:
        """Определяет язык файла по расширению"""
        extensions = {
            '.py': 'python',
            '.md': 'markdown',
            '.yaml': 'yaml', '.yml': 'yaml',
            '.json': 'json',
            '.txt': 'text',
            '.ini': 'ini',
            '.cfg': 'config',
            '.xml': 'xml',
            '.html': 'html',
            '.css': 'css',
            '.js': 'javascript',
            '.ts': 'typescript',
        }
        return extensions.get(file_path.suffix.lower(), 'unknown')

    def _calculate_file_hash(self, file_path: Path) -> str:
        """Вычисляет хэш файла"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except:
            return ""