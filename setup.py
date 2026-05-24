from pathlib import Path
from setuptools import find_packages, setup

def parse_requirements(filename: str) -> list[str]:
    return [
        line.strip()
        for line in Path(filename).read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]

setup(
    name="test-api",
    version="1.0.0",
    packages=find_packages(),
    install_requires=parse_requirements("requirements.txt"),
    extras_require={
        "test": parse_requirements("requirements-test.txt"),
    },
    entry_points={
        "console_scripts": [
            "api=app.entrypoints.main:run",
            "migrate=app.entrypoints.migrate:run",
            "makemigrations=app.entrypoints.migrate:generate",
        ],
    },
)
