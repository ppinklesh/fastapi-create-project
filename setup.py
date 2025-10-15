"""Setup configuration for fastapi-scaffold CLI tool"""
from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="fastapi-create-project",
    version="0.1.0",
    author="Pinklesh Parjapati",
    author_email="ppinklesh@gmail.com",
    description="Automated FastAPI project generator with complete setup - creates scaffolding, venv, installs dependencies, and initializes database",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/pinkleshparjapati/fastapi-create-project",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Code Generators",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=[
        "typer>=0.9.0",
        "rich>=13.0.0",
    ],
    keywords=[
        "fastapi",
        "scaffold",
        "generator",
        "cli",
        "boilerplate",
        "template",
        "project-generator",
        "alembic",
        "sqlalchemy",
        "poetry",
    ],
    entry_points={
        "console_scripts": [
            "fastapi-create-project=fastapi_scaffold.cli:main",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/pinkleshparjapati/fastapi-create-project/issues",
        "Source": "https://github.com/pinkleshparjapati/fastapi-create-project",
    },
)

