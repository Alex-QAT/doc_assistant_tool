# Интерфейс
# c:\Gitlocal\doc_assist_tool\src\doc_assist\cli\interface.py
import argparse
import sys
from pathlib import Path
import json
import pyperclip

from ..models.project import ProjectConfig
from ..core.analyzer import ProjectAnalyzer
from ..core.context_builder import ContextBuilder


def main():
    parser = argparse.ArgumentParser(
        description='DocAssist - Intelligent Project Documentation Assistant',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s pre "Add SN file validation"
  %(prog)s pre "Fix TMK upload bug" --copy
  %(prog)s pre "Refactor database module" --output context.txt
  %(prog)s post --commit "Added validation" --version 1.2.0
  %(prog)s analyze --config ./config/kdh_project.yaml
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Pre-analysis command
    pre_parser = subparsers.add_parser('pre', help='Pre-analysis: prepare context for AI')
    pre_parser.add_argument('task', help='Task description for AI')
    pre_parser.add_argument('--config', '-c', default='./config/kdh_project.yaml',
                            help='Project configuration file')
    pre_parser.add_argument('--output', '-o', help='Output file for context')
    pre_parser.add_argument('--copy', action='store_true', help='Copy to clipboard')
    pre_parser.add_argument('--max-files', type=int, default=8,
                            help='Maximum number of files to include')
    pre_parser.add_argument('--verbose', '-v', action='store_true',
                            help='Verbose output')

    # Post-analysis command
    post_parser = subparsers.add_parser('post', help='Post-analysis: update documentation')
    post_parser.add_argument('--config', '-c', default='./config/kdh_project.yaml',
                             help='Project configuration file')
    post_parser.add_argument('--commit', '-m', help='Commit message for changes')
    post_parser.add_argument('--version', help='Version tag for documentation')
    post_parser.add_argument('--dry-run', action='store_true',
                             help='Show what would be updated without making changes')

    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze project structure')
    analyze_parser.add_argument('--config', '-c', default='./config/kdh_project.yaml',
                                help='Project configuration file')
    analyze_parser.add_argument('--output', '-o', help='Output analysis to JSON file')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Загружаем конфигурацию
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"❌ Config file not found: {config_path}")
        sys.exit(1)

    try:
        config = ProjectConfig.from_yaml(config_path)
    except Exception as e:
        print(f"❌ Error loading config: {e}")
        sys.exit(1)

    if args.command == 'pre':
        run_pre_analysis(config, args)
    elif args.command == 'post':
        run_post_analysis(config, args)
    elif args.command == 'analyze':
        run_analysis(config, args)


def run_pre_analysis(config: ProjectConfig, args):
    """Выполняет Pre-анализ и строит контекст"""
    print(f"🔍 Starting pre-analysis for: {config.name}")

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
    print(f"✅ Context built successfully!")
    print(f"   Files included: {len(result['files_included'])}")
    print(f"   Estimated tokens: {result['estimated_tokens']:,}")
    print(f"   Strategy: {result['context_strategy']}")

    # Сохраняем/копируем результат
    if args.copy:
        try:
            pyperclip.copy(result['prompt'])
            print("📋 Context copied to clipboard!")
        except Exception as e:
            print(f"⚠️  Could not copy to clipboard: {e}")

    if args.output:
        output_path = Path(args.output)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(result['prompt'])
        print(f"💾 Context saved to: {output_path}")

    if not args.copy and not args.output:
        # Показываем начало промпта
        print("\n" + "=" * 60)
        print("CONTEXT PREVIEW (first 1000 chars):")
        print("=" * 60)
        print(result['prompt'][:1000] + "..." if len(result['prompt']) > 1000 else result['prompt'])
        print("=" * 60)
        print("\n💡 Use --copy to copy to clipboard or --output to save to file")


def run_post_analysis(config: ProjectConfig, args):
    """Выполняет Post-анализ и обновляет документацию"""
    print(f"📝 Starting post-analysis for: {config.name}")

    # TODO: Реализовать Post-анализ
    print("⚠️  Post-analysis is not implemented yet")
    print(f"   Would update documentation with commit: {args.commit}")
    print(f"   Version: {args.version}")

    if args.dry_run:
        print("   DRY RUN: No changes made")


def run_analysis(config: ProjectConfig, args):
    """Анализирует проект и выводит информацию"""
    print(f"📊 Analyzing project: {config.name}")

    analyzer = ProjectAnalyzer(config)
    analysis = analyzer.analyze()

    # Выводим статистику
    print("\n📈 PROJECT STATISTICS:")
    print(f"   Total files: {analysis.total_files}")
    print(f"   Total lines: {analysis.total_lines:,}")
    print(f"   Python files: {analysis.stats.get('python_files', 0)}")
    print(f"   Test files: {analysis.stats.get('test_files', 0)}")
    print(f"   Page Objects: {analysis.stats.get('page_objects', 0)}")
    print(f"   Dependencies: {analysis.stats.get('dependencies_count', 0)}")

    # Сохраняем в JSON если нужно
    if args.output:
        output_data = {
            'project': {
                'name': config.name,
                'root_path': str(config.root_path),
                'description': config.description
            },
            'stats': analysis.stats,
            'files': {
                path: {
                    'size': info.size,
                    'lines': info.lines,
                    'language': info.language,
                    'functions': info.functions,
                    'classes': info.classes,
                    'dependencies': info.dependencies
                }
                for path, info in analysis.files.items()
            }
        }

        output_path = Path(args.output)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        print(f"\n💾 Analysis saved to: {output_path}")


if __name__ == '__main__':
    main()