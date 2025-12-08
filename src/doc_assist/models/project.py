# Модель проекта
# c:\Gitlocal\doc_assist_tool\src\doc_assist\models\project.py
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from pathlib import Path
import yaml


@dataclass
class FileInfo:
    """Информация о файле проекта"""
    path: Path
    relative_path: str
    size: int
    lines: int
    language: str
    dependencies: List[str] = field(default_factory=list)
    functions: List[str] = field(default_factory=list)
    classes: List[str] = field(default_factory=list)
    hash: str = ""

    @property
    def is_source_code(self) -> bool:
        return self.path.suffix in ['.py', '.js', '.ts', '.java']


@dataclass
class ProjectConfig:
    """Конфигурация для анализа конкретного проекта"""
    name: str
    root_path: Path
    description: str = ""

    # Пути для анализа
    source_dirs: List[str] = field(default_factory=lambda: ['src', 'tests', 'utils', 'pages', 'config'])
    exclude_patterns: List[str] = field(default_factory=lambda: [
        '__pycache__', '.git', '.venv', 'venv', 'node_modules',
        '*.pyc', '*.log', '*.tmp'
    ])

    # Ключевые файлы для контекста
    key_files: List[str] = field(default_factory=lambda: [
        'README.md', 'PROJECT_MAP.md', 'requirements.txt',
        'pytest.ini', 'conftest.py', 'config/settings.py'
    ])

    # Маппинг типов задач на файлы
    task_patterns: Dict[str, Dict[str, List[str]]] = field(default_factory=dict)

    @classmethod
    def from_yaml(cls, config_path: Path) -> 'ProjectConfig':
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)

        # Обрабатываем task_patterns (поддержка старого и нового формата)
        raw_task_patterns = config_data.get('task_patterns', {})
        processed_task_patterns = {}

        for pattern_key, pattern_value in raw_task_patterns.items():
            if isinstance(pattern_value, list):
                # Старый формат: 'hsm': ['file1.py', 'file2.py']
                processed_task_patterns[pattern_key] = {
                    'keywords': [pattern_key],
                    'files': pattern_value
                }
            else:
                # Новый формат: 'hsm': {'keywords': [...], 'files': [...]}
                processed_task_patterns[pattern_key] = pattern_value

        return cls(
            name=config_data['name'],
            root_path=Path(config_data['root_path']),
            description=config_data.get('description', ''),
            source_dirs=config_data.get('source_dirs', []),
            exclude_patterns=config_data.get('exclude_patterns', []),
            key_files=config_data.get('key_files', []),
            task_patterns=processed_task_patterns
        )

    @classmethod
    def from_yaml(cls, config_path: Path) -> 'ProjectConfig':
        """Загружает конфигурацию из YAML файла"""
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)

        return cls(
            name=config_data['name'],
            root_path=Path(config_data['root_path']),
            description=config_data.get('description', ''),
            source_dirs=config_data.get('source_dirs', []),
            exclude_patterns=config_data.get('exclude_patterns', []),
            key_files=config_data.get('key_files', []),
            task_patterns=config_data.get('task_patterns', {})
        )

    def save(self, config_path: Path):
        """Сохраняет конфигурацию в YAML файл"""
        config_data = {
            'name': self.name,
            'root_path': str(self.root_path),
            'description': self.description,
            'source_dirs': self.source_dirs,
            'exclude_patterns': self.exclude_patterns,
            'key_files': self.key_files,
            'task_patterns': self.task_patterns
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)


@dataclass
class ProjectAnalysis:
    """Результат анализа проекта"""
    project: ProjectConfig
    files: Dict[str, FileInfo] = field(default_factory=dict)
    stats: Dict[str, any] = field(default_factory=dict)
    dependencies_graph: Dict[str, List[str]] = field(default_factory=dict)
    readme_summary: str = ""
    project_map_summary: str = ""

    @property
    def total_files(self) -> int:
        return len(self.files)

    @property
    def total_lines(self) -> int:
        return sum(f.lines for f in self.files.values())