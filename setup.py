# Установка (альтернатива)
from setuptools import setup, find_packages

setup(
    name="doc-assist-tool",
    version="0.1.0",
    description="Интеллектуальный ассистент документации проектов",
    author="KDH Autotest Team",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "PyYAML>=6.0",
        "pyperclip>=1.8.2",
    ],
    entry_points={
        "console_scripts": [
            "doc-assist=doc_assist.cli.interface:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Documentation",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
    ],
)