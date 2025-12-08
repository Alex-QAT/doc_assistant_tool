# Генератор отчётов

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Tuple
from collections import defaultdict, Counter

from ..models.project import ProjectAnalysis


class ReportGenerator:
    """Генератор отчётов в Markdown формате"""

    @staticmethod
    def generate_markdown_report(analysis: ProjectAnalysis,
                                 output_path: Path = None) -> str:
        """Генерирует Markdown отчёт"""

        # Собираем данные для отчёта
        stats = analysis.stats
        files = analysis.files

        # Находим самые большие файлы
        largest_files = sorted(
            [(info.relative_path, info.lines) for info in files.values() if info.lines > 0],
            key=lambda x: x[1],
            reverse=True
        )[:10]

        # Анализируем зависимости
        dependency_analysis = ReportGenerator._analyze_dependencies(analysis)

        # Анализируем тестовые файлы
        test_analysis = ReportGenerator._analyze_test_files(files)

        # Генерируем рекомендации
        recommendations = ReportGenerator._generate_recommendations(analysis)

        # Анализируем архитектуру
        architecture_analysis = ReportGenerator._analyze_architecture(files)

        # Строим отчёт
        report = f"""# 📊 АНАЛИЗ ПРОЕКТА: {analysis.project.name}
**Дата анализа:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Версия инструмента:** doc-assist-tool v0.1.0

## 📈 ОСНОВНАЯ СТАТИСТИКА

| Метрика | Значение |
|---------|----------|
| Всего файлов | {stats.get('total_files', 0)} |
| Всего строк кода | {stats.get('total_lines', 0):,} |
| Python файлов | {stats.get('python_files', 0)} |
| Тестовых файлов | {stats.get('test_files', 0)} |
| Page Objects | {stats.get('page_objects', 0)} |
| Зависимостей между файлами | {stats.get('dependencies_count', 0)} |

## 📁 СТРУКТУРА ПРОЕКТА

### Распределение файлов:
{ReportGenerator._generate_file_tree(files)}

### Крупнейшие файлы (топ-{min(10, len(largest_files))}):
{ReportGenerator._format_largest_files(largest_files)}

## 🔗 АНАЛИЗ ЗАВИСИМОСТЕЙ

### Самые используемые модули:
{ReportGenerator._format_top_dependencies(dependency_analysis['top_used'])}

### Ключевые зависимости:
{dependency_analysis['key_dependencies_graph']}


## 🧪 ТЕСТОВОЕ ПОКРЫТИЕ

{test_analysis}

## 🎯 РЕКОМЕНДАЦИИ

{recommendations}

---

*Отчёт сгенерирован автоматически инструментом doc-assist-tool v0.1.0*
"""

        # Сохраняем если указан путь
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(report)

        return report

    # В _generate_file_tree меняем:
    @staticmethod
    def _generate_file_tree(files: Dict[str, Any]) -> str:
        """Генерирует текстовое дерево структуры файлов"""
        # Группируем по уровням вложенности
        from collections import defaultdict

        # Разбиваем пути на уровни
        levels = defaultdict(list)
        max_depth = 0

        for file_path, file_info in files.items():
            if file_info.lines == 0:
                continue  # Пропускаем пустые файлы

            # Считаем глубину вложенности
            parts = file_path.split('/')
            depth = len(parts) - 1
            max_depth = max(max_depth, depth)

            # Сохраняем с информацией о глубине
            levels[depth].append({
                'path': file_path,
                'name': parts[-1],
                'lines': file_info.lines,
                'parts': parts,
                'is_dir': len(parts) > 1 and '.' not in parts[-1]  # Упрощённо
            })

        # Строим дерево с отступами
        tree_lines = []

        # Сначала корневые файлы (depth = 0)
        root_files = levels.get(0, [])
        if root_files:
            tree_lines.append("📁 Корень проекта:")
            for item in sorted(root_files, key=lambda x: x['lines'], reverse=True):
                tree_lines.append(f"  ├── {item['name']} ({item['lines']} строк)")

        # Затем вложенные директории
        for depth in range(1, max_depth + 1):
            items = levels.get(depth, [])
            if not items:
                continue

            # Группируем по родительским директориям
            dir_groups = defaultdict(list)
            for item in items:
                parent = '/'.join(item['parts'][:-1]) if len(item['parts']) > 1 else ''
                dir_groups[parent].append(item)

            # Выводим каждую директорию
            for parent_dir, dir_items in dir_groups.items():
                if parent_dir:
                    # Вычисляем отступ по глубине
                    indent = "  " * (parent_dir.count('/') + 1)
                    dir_name = parent_dir.split('/')[-1] if '/' in parent_dir else parent_dir
                    total_lines = sum(item['lines'] for item in dir_items)
                    tree_lines.append(f"{indent}📁 {dir_name}/ ({len(dir_items)} файлов, {total_lines} строк):")

                    # Файлы в директории
                    for item in sorted(dir_items, key=lambda x: x['lines'], reverse=True):
                        file_indent = indent + "  "
                        # Обрезаем длинные имена
                        display_name = item['name']
                        if len(display_name) > 30:
                            display_name = display_name[:27] + "..."
                        tree_lines.append(f"{file_indent}├── {display_name} ({item['lines']} строк)")

        return '\n'.join(tree_lines)

    @staticmethod
    def _format_largest_files(largest_files: List[Tuple[str, int]]) -> str:
        """Форматирует список крупнейших файлов"""
        if not largest_files:
            return "Нет файлов с содержимым"

        lines = []
        for i, (file_path, lines_count) in enumerate(largest_files, 1):
            lines.append(f"{i}. `{file_path}` - {lines_count} строк")
        return '\n'.join(lines)

    @staticmethod
    def _analyze_dependencies(analysis: ProjectAnalysis) -> Dict:
        """Анализирует зависимости между файлами"""
        # Считаем сколько раз каждый файл используется
        usage_count = Counter()
        for file_path, deps in analysis.dependencies_graph.items():
            for dep in deps:
                if dep in analysis.files:  # Только если зависимость это файл в проекте
                    usage_count[dep] += 1

        # Топ-5 самых используемых модулей
        top_used = usage_count.most_common(5)

        # Строим простой граф ключевых зависимостей
        key_deps = []
        for file_path, info in analysis.files.items():
            # print(f"DEBUG: {file_path} dependencies: {info.dependencies}") # отладочный вывод
            if info.dependencies and len(info.dependencies) >= 1:   # число найденых зависимостей у файла (это фильтр для вывода)
                deps_str = ', '.join(info.dependencies[:3])
                # Убрать ограничение - показывать все зависимости для отчёта
                # Или увеличить лимит:
                max_deps_to_show = 0  # 0 для полного вывода либо число ограничивающее вывод например 3
                if max_deps_to_show and len(info.dependencies) > max_deps_to_show:
                    deps_str = ', '.join(info.dependencies[:max_deps_to_show])
                    deps_str += f" ... (+{len(info.dependencies) - max_deps_to_show})"
                else:
                    deps_str = ', '.join(info.dependencies)
                key_deps.append(f"{file_path} → [{deps_str}]")

        graph_text = '\n'.join(key_deps[:5]) if key_deps else "Нет сложных зависимостей"

        return {
            'top_used': top_used,
            'key_dependencies_graph': graph_text
        }
        # Также показываем файлы которые являются зависимостями для других
        dependency_of = defaultdict(list)
        for file_path, deps in analysis.dependencies_graph.items():
            for dep in deps:
                dependency_of[dep].append(file_path)

        # Добавляем в key_deps файлы которые важны как зависимости
        for dep_file, used_by in dependency_of.items():
            if len(used_by) >= 2:  # Если используется в 2+ файлах
                key_deps.append(f"{dep_file} ← используется в: {', '.join(used_by[:3])}")

    @staticmethod
    def _format_top_dependencies(top_used: List[Tuple[str, int]]) -> str:
        """Форматирует топ зависимостей"""
        if not top_used:
            return "Зависимости не обнаружены"

        lines = []
        for i, (module, count) in enumerate(top_used, 1):
            lines.append(f"{i}. **`{module}`** ← используется в {count} файлах")
        return '\n'.join(lines)

    @staticmethod
    def _analyze_test_files(files: Dict[str, Any]) -> str:
        """Анализирует тестовые файлы"""
        test_files = []
        total_test_functions = 0

        for file_path, info in files.items():
            if 'test' in file_path.lower() and file_path.endswith('.py'):
                # Считаем тестовые функции
                test_functions = [f for f in info.functions if f.startswith('test_')]
                test_count = len(test_functions)
                total_test_functions += test_count

                if test_count > 0:
                    test_files.append((file_path, test_count, info.lines, test_functions[:3]))  # Берём 3 первые функции

        if not test_files:
            return "### 🧪 Тестовые файлы\nТестовые файлы не найдены"

        # Сортируем по количеству тестов
        test_files.sort(key=lambda x: x[1], reverse=True)

        lines = ["### 🧪 Тестовые файлы:"]
        lines.append(f"**Всего тестовых функций:** {total_test_functions} в {len(test_files)} файлах\n")

        for file_path, test_count, line_count, sample_funcs in test_files:  # если поставить перед test_files[:6] - Показываем топ-6
            funcs_text = ""
            if sample_funcs:
                funcs_text = f" (напр.: {', '.join(sample_funcs)})"

            # Красивое имя файла
            short_name = file_path
            if len(short_name) > 40:
                short_name = "..." + short_name[-37:]

            lines.append(f"- `{short_name}` - {test_count} тестов{funcs_text}")

        # # Если показываем ТОП-6
        # if len(test_files) > 6:
        #     lines.append(f"- ... и ещё {len(test_files) - 6} тестовых файлов")

        # Анализ покрытия
        python_files = sum(1 for info in files.values() if info.path.suffix == '.py')
        if python_files > 0:
            coverage_ratio = len(test_files) / python_files * 100
            if coverage_ratio < 30:
                lines.append(f"\n⚠️ **Низкое покрытие:** только {coverage_ratio:.1f}% Python файлов имеют тесты")
            elif coverage_ratio > 70:
                lines.append(f"\n✅ **Отличное покрытие:** {coverage_ratio:.1f}% Python файлов имеют тесты")
            else:
                lines.append(f"\n📊 **Покрытие:** {coverage_ratio:.1f}% Python файлов имеют тесты")

        return '\n'.join(lines)

    @staticmethod
    def _generate_recommendations(analysis: ProjectAnalysis) -> str:
        """Генерирует рекомендации по улучшению"""
        recommendations = []

        # Проверяем большие файлы
        large_files = []
        for file_path, info in analysis.files.items():
            if info.lines > 200 and file_path.endswith('.py'):
                large_files.append((file_path, info.lines))

        if large_files:
            largest = max(large_files, key=lambda x: x[1])
            rec_text = (
                f"### 1. 🐘 Большие файлы\n"
                f"Файл `{largest[0]}` ({largest[1]} строк) превышает рекомендуемые 200 строк.\n"
                f"**Рекомендация:** Рассмотрите рефакторинг на несколько модулей."
            )
            recommendations.append(rec_text)

        # Проверяем зависимости
        deps_count = analysis.stats.get('dependencies_count', 0)
        if deps_count > 100:
            rec_text = (
                f"### 2. 🕸️ Высокая связанность\n"
                f"Проект имеет {deps_count} зависимостей между файлами.\n"
                f"**Рекомендация:** Упростите архитектуру, уменьшите coupling."
            )
            recommendations.append(rec_text)

        # Проверяем файлы без функций/классов (возможно только импорты)
        utility_files = []
        for file_path, info in analysis.files.items():
            if (file_path.endswith('.py') and
                    not info.functions and
                    not info.classes and
                    info.lines > 10):
                utility_files.append(file_path)

        if utility_files:
            rec_text = (
                f"### 3. 📦 Файлы-утилиты\n"
                f"Найдены файлы без явных функций/классов: {len(utility_files)} шт.\n"
                f"**Рекомендация:** Проверьте необходимость этих файлов или добавьте структуру."
            )
            recommendations.append(rec_text)

        # Проверяем тестовое покрытие
        test_files_count = analysis.stats.get('test_files', 0)
        python_files_count = analysis.stats.get('python_files', 0)

        if python_files_count > 0:
            test_coverage_percent = (test_files_count / python_files_count) * 100
            if test_coverage_percent < 30:
                rec_text = (
                    f"### 4. 🧪 Низкое тестовое покрытие\n"
                    f"Только {test_coverage_percent:.1f}% файлов являются тестами.\n"
                    f"**Рекомендация:** Добавьте тесты для ключевых модулей."
                )
                recommendations.append(rec_text)

        if not recommendations:
            recommendations.append(
                "### 🎉 Отличная работа!\nАрхитектура проекта выглядит хорошо. Продолжайте в том же духе!")

        return '\n\n'.join(recommendations)

    @staticmethod
    def _analyze_architecture(files: Dict[str, Any]) -> str:
        """Анализирует архитектурные проблемы"""
        issues = []

        # Ищем файлы с большим количеством зависимостей
        high_coupling_files = []
        for file_path, info in files.items():
            if file_path.endswith('.py') and len(info.dependencies) > 5:
                high_coupling_files.append((file_path, len(info.dependencies)))

        if high_coupling_files:
            high_coupling_files.sort(key=lambda x: x[1], reverse=True)
            top_file = high_coupling_files[0]
            issues.append(f"**Высокая связанность:** `{top_file[0]}` имеет {top_file[1]} зависимостей")

        # Ищем файлы с большим количеством функций
        many_funcs_files = []
        for file_path, info in files.items():
            if file_path.endswith('.py') and len(info.functions) > 10:
                many_funcs_files.append((file_path, len(info.functions)))

        if many_funcs_files:
            top_file = max(many_funcs_files, key=lambda x: x[1])
            issues.append(f"**Много функций:** `{top_file[0]}` содержит {top_file[1]} функций")

        if not issues:
            return "### 🏗️ Архитектура\nАрхитектура проекта выглядит хорошо. ✅"

        return "### 🏗️ Архитектурные наблюдения\n" + "\n".join([f"- {issue}" for issue in issues])