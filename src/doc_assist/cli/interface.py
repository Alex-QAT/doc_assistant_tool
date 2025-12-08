# Интерфейс
# c:\Gitlocal\doc_assist_tool\src\doc_assist\cli\interface.py
import argparse
import sys
import json
from pathlib import Path
import pyperclip
from datetime import datetime

from ..models.project import ProjectConfig
from ..core.analyzer import ProjectAnalyzer
from ..core.context_builder import ContextBuilder
from ..utils.report_generator import ReportGenerator  # <-- Добавили импорт


def main():
    parser = argparse.ArgumentParser(
        description='DocAssist - Интеллектуальный ассистент документации проектов',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры:
  %(prog)s pre "Добавить валидацию SN файлов"
  %(prog)s pre "Исправить баг TMK" --copy
  %(prog)s analyze --config ./config/kdh_project.yaml --markdown report.md
  %(prog)s analyze --config ./config/kdh_project.yaml --markdown -
  %(prog)s post --commit "Добавлена фича" --version 1.2.0
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Команда для выполнения')

    # Pre-analysis command
    pre_parser = subparsers.add_parser('pre', help='Pre-анализ: подготовить контекст для нейросети')
    pre_parser.add_argument('task', help='Описание задачи для нейросети')
    pre_parser.add_argument('--config', '-c', default='./config/kdh_project.yaml',
                            help='Файл конфигурации проекта')
    pre_parser.add_argument('--output', '-o', help='Файл для сохранения контекста')
    pre_parser.add_argument('--copy', action='store_true', help='Скопировать в буфер обмена')
    pre_parser.add_argument('--max-files', type=int, default=8,
                            help='Максимальное количество файлов для включения')
    pre_parser.add_argument('--verbose', '-v', action='store_true',
                            help='Подробный вывод')

    # Post-analysis command
    post_parser = subparsers.add_parser('post', help='Post-анализ: обновить документацию')
    post_parser.add_argument('--config', '-c', default='./config/kdh_project.yaml',
                             help='Файл конфигурации проекта')
    post_parser.add_argument('--commit', '-m', help='Сообщение коммита для изменений')
    post_parser.add_argument('--version', help='Версия для документации')
    post_parser.add_argument('--dry-run', action='store_true',
                             help='Показать что будет обновлено без внесения изменений')

    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Анализ структуры проекта')
    analyze_parser.add_argument('--config', '-c', default='./config/kdh_project.yaml',
                                help='Файл конфигурации проекта')
    analyze_parser.add_argument('--output', '-o', help='Сохранить анализ в JSON файл')
    analyze_parser.add_argument('--markdown', '-md',
                                help='Сгенерировать Markdown отчёт (используйте "-" для вывода в консоль)')
    analyze_parser.add_argument('--html', help='Сгенерировать HTML отчёт (в разработке)')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Загружаем конфигурацию
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"❌ Файл конфигурации не найден: {config_path}")
        sys.exit(1)

    try:
        config = ProjectConfig.from_yaml(config_path)
    except Exception as e:
        print(f"❌ Ошибка загрузки конфигурации: {e}")
        sys.exit(1)

    if args.command == 'pre':
        run_pre_analysis(config, args)
    elif args.command == 'post':
        run_post_analysis(config, args)
    elif args.command == 'analyze':
        run_analysis(config, args)


def run_pre_analysis(config: ProjectConfig, args):
    """Выполняет Pre-анализ и строит контекст"""
    print(f"🔍 Начинаю pre-анализ для: {config.name}")

    # Анализируем проект
    analyzer = ProjectAnalyzer(config)
    analysis = analyzer.analyze()

    # Строим контекст
    context_builder = ContextBuilder(analysis)
    result = context_builder.build_pre_analysis_prompt(
        task_description=args.task,
        max_files=args.max_files
    )

    # Выводим информацию
    print(f"✅ Контекст успешно построен!")
    print(f"   Включено файлов: {len(result['files_included'])}")
    print(f"   Примерно токенов: {result['estimated_tokens']:,}")
    print(f"   Стратегия: {result['context_strategy']}")

    # Сохраняем/копируем результат
    if args.copy:
        try:
            pyperclip.copy(result['prompt'])
            print("📋 Контекст скопирован в буфер обмена!")
        except Exception as e:
            print(f"⚠️  Не удалось скопировать в буфер обмена: {e}")

    if args.output:
        output_path = Path(args.output)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(result['prompt'])
        print(f"💾 Контекст сохранён в: {output_path}")

    if not args.copy and not args.output:
        # Показываем начало промпта
        print("\n" + "=" * 60)
        print("ПРЕДПРОСМОТР КОНТЕКСТА (первые 1000 символов):")
        print("=" * 60)
        print(result['prompt'][:1000] + "..." if len(result['prompt']) > 1000 else result['prompt'])
        print("=" * 60)
        print("\n💡 Используйте --copy чтобы скопировать в буфер или --output чтобы сохранить в файл")


def run_post_analysis(config: ProjectConfig, args):
    """Выполняет Post-анализ и обновляет документацию"""
    print(f"📝 Начинаю post-анализ для: {config.name}")

    # TODO: Реализовать Post-анализ
    print("⚠️  Post-анализ ещё не реализован")
    print(f"   Будет обновлена документация с коммитом: {args.commit}")
    print(f"   Версия: {args.version}")

    if args.dry_run:
        print("   ТЕСТОВЫЙ РЕЖИМ: Изменения не будут сохранены")


def run_analysis(config: ProjectConfig, args):
    """Анализирует проект и выводит информацию"""
    print(f"📊 Анализирую проект: {config.name}")

    analyzer = ProjectAnalyzer(config)
    analysis = analyzer.analyze()

    # Выводим статистику
    print("\n📈 СТАТИСТИКА ПРОЕКТА:")
    print(f"   Всего файлов: {analysis.total_files}")
    print(f"   Всего строк: {analysis.total_lines:,}")
    print(f"   Python файлов: {analysis.stats.get('python_files', 0)}")
    print(f"   Тестовых файлов: {analysis.stats.get('test_files', 0)}")
    print(f"   Page Objects: {analysis.stats.get('page_objects', 0)}")
    print(f"   Зависимостей: {analysis.stats.get('dependencies_count', 0)}")

    # Генерируем Markdown отчёт если нужно
    if args.markdown:
        try:
            md_report = ReportGenerator.generate_markdown_report(analysis)

            if args.markdown == '-':  # Вывод в консоль
                print("\n" + "=" * 60)
                print("MARKDOWN ОТЧЁТ:")
                print("=" * 60)
                print(md_report[:1500] + "..." if len(md_report) > 1500 else md_report)
                print("=" * 60)
            else:  # Сохраняем в файл
                output_path = Path(args.markdown)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(md_report)
                print(f"\n📝 Markdown отчёт сохранён в: {output_path}")

        except Exception as e:
            print(f"⚠️  Ошибка генерации Markdown отчёта: {e}")

    # Генерируем HTML отчёт если нужно (пока заглушка)
    if args.html:
        print(f"⚠️  HTML отчёты ещё не реализованы. Используйте --markdown")

    # Сохраняем в JSON если нужно
    if args.output:
        try:
            output_data = {
                'project': {
                    'name': config.name,
                    'root_path': str(config.root_path),
                    'description': config.description,
                    'version': '0.1.0',
                    'analyzed_at': datetime.now().isoformat()
                },
                'stats': analysis.stats,
                'files': {
                    path: {
                        'size': info.size,
                        'lines': info.lines,
                        'language': info.language,
                        'functions': info.functions,
                        'classes': info.classes,
                        'dependencies': info.dependencies,
                        'hash': info.hash
                    }
                    for path, info in analysis.files.items()
                },
                'dependencies': analysis.dependencies_graph
            }

            output_path = Path(args.output)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)

            print(f"\n💾 Анализ сохранён в JSON: {output_path}")

        except Exception as e:
            print(f"❌ Ошибка сохранения JSON: {e}")


if __name__ == '__main__':
    main()