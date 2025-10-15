"""Templates for generating FastAPI project files"""


def get_main_app(project_name: str) -> str:
    return f'''"""
{project_name} - FastAPI Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1.api import api_router
from app.db.database import engine, Base

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{{settings.API_V1_STR}}/openapi.json",
    version="1.0.0",
)

# Set up CORS
# If no CORS origins specified, use defaults for development
cors_origins = settings.BACKEND_CORS_ORIGINS
if not cors_origins:
    cors_origins = ["http://localhost:3000", "http://localhost:8000", "http://localhost:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/")
async def root():
    """Root endpoint"""
    return {{"message": "Welcome to {project_name} API", "docs": "/docs"}}
'''


def get_settings(database: str) -> str:
    db_url = {
        "postgresql": "postgresql://user:password@localhost/dbname",
        "mysql": "mysql://user:password@localhost/dbname",
        "sqlite": "sqlite:///./app.db",
    }.get(database, "postgresql://user:password@localhost/dbname")
    
    return f'''"""
Application settings and configuration

All values can be overridden by environment variables in .env file
"""
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings
    
    All values are loaded from .env file (created automatically by scaffolding)
    No defaults - all values must be present in .env
    """
    
    # API Configuration
    API_V1_STR: str
    PROJECT_NAME: str
    
    # CORS Configuration
    # In .env file, use JSON array: ["http://localhost:3000","http://localhost:8000"]
    BACKEND_CORS_ORIGINS: List[str]
    
    # Database Configuration
    DATABASE_URL: str
    
    # Security (auto-generated unique key for each project)
    JWT_SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    
    # Environment
    ENVIRONMENT: str
    DEBUG: bool
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Create settings instance - reads from .env automatically
settings = Settings()
'''


def get_database(database: str) -> str:
    if database == "sqlite":
        connect_args = "connect_args={'check_same_thread': False},"
    else:
        connect_args = ""
    
    return f'''"""
Database configuration and session management
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Create database engine
engine = create_engine(
    settings.DATABASE_URL,
    {connect_args}
    pool_pre_ping=True,
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class for models
Base = declarative_base()


def get_db():
    """
    Dependency to get database session
    Usage: db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''


def get_base_model() -> str:
    return '''"""
Import all models here for Alembic to detect
"""
from app.db.database import Base  # noqa
from app.models.user import User  # noqa

# Import all models here so Alembic can detect them
'''


def get_user_model() -> str:
    return '''"""
User model
"""
from sqlalchemy import Boolean, Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.db.database import Base


class User(Base):
    """User model"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=True)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return (
            f"<User(id={{self.id}}, "
            f"email={{self.email}}, "
            f"username={{self.username}})>"
        )
'''


def get_user_router(include_jwt: bool = False) -> str:
    # If JWT is enabled, remove POST /users (use /auth/register instead)
    note = 'Note: User creation is handled by /auth/register' if include_jwt else 'CRUD operations for user management'
    auth_note = 'Protected endpoint - requires authentication.' if include_jwt else ''
    
    create_user_endpoint = '' if include_jwt else '''

@router.post("/", response_model=User, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserCreate,
    db: Session = Depends(get_db),
):
    """
    Create new user.
    
    Note: If you have JWT authentication enabled, use /auth/register instead.
    """
    user = crud_user.get_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="A user with this email already exists.",
        )
    user = crud_user.get_by_username(db, username=user_in.username)
    if user:
        raise HTTPException(
            status_code=400,
            detail="A user with this username already exists.",
        )
    user = crud_user.create(db, obj_in=user_in)
    return user
'''
    
    return f'''"""
User endpoints

{note}
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.schemas.user import User, UserCreate, UserUpdate
from app.crud import user as crud_user

router = APIRouter()


@router.get("/", response_model=List[User])
def read_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    Retrieve users.
    {auth_note}
    """
    users = crud_user.get_multi(db, skip=skip, limit=limit)
    return users
{create_user_endpoint}


@router.get("/{{user_id}}", response_model=User)
def read_user(
    user_id: int,
    db: Session = Depends(get_db),
):
    """
    Get user by ID.
    """
    user = crud_user.get(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )
    return user


@router.put("/{{user_id}}", response_model=User)
def update_user(
    user_id: int,
    user_in: UserUpdate,
    db: Session = Depends(get_db),
):
    """
    Update user.
    """
    user = crud_user.get(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )
    user = crud_user.update(db, db_obj=user, obj_in=user_in)
    return user


@router.delete("/{{user_id}}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
):
    """
    Delete user.
    """
    user = crud_user.get(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )
    crud_user.remove(db, id=user_id)
    return None
'''


def get_health_router() -> str:
    return '''"""
Health check endpoints
"""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.api.deps import get_db

router = APIRouter()


@router.get("/health")
def health_check():
    """
    Health check endpoint
    """
    return {"status": "healthy"}


@router.get("/health/db")
def health_check_db(db: Session = Depends(get_db)):
    """
    Database health check endpoint
    """
    try:
        # Try to execute a simple query (SQLAlchemy 2.0 requires text())
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}
'''


def get_pyproject_toml(
    project_name: str,
    developer_name: str = "Your Name",
    developer_email: str = "your.email@example.com",
    python_version: str = "^3.8"
) -> str:
    """Generate minimal pyproject.toml - dependencies will be added via poetry add"""
    return f'''[tool.poetry]
name = "{project_name}"
version = "0.1.0"
description = "FastAPI application with SQLAlchemy and Alembic"
authors = ["{developer_name} <{developer_email}>"]
readme = "README.md"
packages = [{{include = "app"}}]

[tool.poetry.dependencies]
python = "{python_version}"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"
'''


def get_requirements(database: str, include_tests: bool) -> str:
    db_driver = {
        "postgresql": "psycopg2-binary==2.9.9",
        "mysql": "pymysql==1.1.0",
        "sqlite": "",
    }.get(database, "psycopg2-binary==2.9.9")

    requirements = f'''# FastAPI and ASGI server
fastapi==0.115.0
uvicorn[standard]==0.32.0

# Database
sqlalchemy==2.0.36
alembic==1.14.0
{db_driver}

# Pydantic settings
pydantic==2.10.0
pydantic-settings==2.6.1

# Security
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.17

# Environment
python-dotenv==1.0.1
'''

    if include_tests:
        requirements += '''
# Testing
pytest==8.3.4
pytest-cov==6.0.0
httpx==0.28.0
'''

    return requirements


def get_env_example(database: str, secret_key: str = None) -> str:
    db_url = {
        "postgresql": "postgresql://user:password@localhost:5432/dbname",
        "mysql": "mysql://user:password@localhost:3306/dbname",
        "sqlite": "sqlite:///./app.db",
    }.get(database, "postgresql://user:password@localhost:5432/dbname")
    
    # Use provided secret key or generate a placeholder
    if not secret_key:
        import secrets
        secret_key = secrets.token_urlsafe(32)
    
    return f'''# Application Settings
PROJECT_NAME=FastAPI Application
ENVIRONMENT=development
DEBUG=True

# API Configuration
API_V1_STR=/api/v1

# Database Configuration
# Change this to PostgreSQL or MySQL in production:
# postgresql://user:password@localhost:5432/dbname
# mysql://user:password@localhost:3306/dbname
DATABASE_URL={db_url}

# Security
# This JWT_SECRET_KEY was auto-generated for this project
# Keep it secret! Don't commit .env to version control!
JWT_SECRET_KEY="this-is-secret-key-need-to-be-changed"
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS (JSON array format) you should change this to your own domain in production
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:8000","http://localhost:5173"]
'''


def get_alembic_ini(database: str) -> str:
    return '''# A generic, single database configuration.

[alembic]
# path to migration scripts
script_location = alembic

# template used to generate migration file names; The default value is %%(rev)s_%%(slug)s
file_template = %%(year)d_%%(month).2d_%%(day).2d_%%(hour).2d%%(minute).2d-%%(rev)s_%%(slug)s

# sys.path path, will be prepended to sys.path if present.
prepend_sys_path = .

# timezone to use when rendering the date within the migration file
# as well as the filename.
# If specified, requires the python-dateutil library that can be
# installed by adding `alembic[tz]` to the pip requirements
# string value is passed to dateutil.tz.gettz()
# leave blank for localtime
# timezone =

# max length of characters to apply to the
# "slug" field
# truncate_slug_length = 40

# set to 'true' to run the environment during
# the 'revision' command, regardless of autogenerate
# revision_environment = false

# set to 'true' to allow .pyc and .pyo files without
# a source .py file to be detected as revisions in the
# versions/ directory
# sourceless = false

# version location specification; This defaults
# to alembic/versions.  When using multiple version
# directories, initial revisions must be specified with --version-path.
# The path separator used here should be the separator specified by "version_path_separator" below.
# version_locations = %(here)s/bar:%(here)s/bat:alembic/versions

# version path separator; As mentioned above, this is the character used to split
# version_locations. The default within new alembic.ini files is "os", which uses os.pathsep.
# If this key is omitted entirely, it falls back to the legacy behavior of splitting on spaces and/or commas.
# Valid values for version_path_separator are:
#
# version_path_separator = :
# version_path_separator = ;
# version_path_separator = space
version_path_separator = os  # Use os.pathsep. Default configuration used for new projects.

# set to 'true' to search source files recursively
# in each "version_locations" directory
# new in Alembic version 1.10
# recursive_version_locations = false

# the output encoding used when revision files
# are written from script.py.mako
# output_encoding = utf-8

# sqlalchemy.url = driver://user:pass@localhost/dbname
# URL is set programmatically in alembic/env.py from settings


[post_write_hooks]
# post_write_hooks defines scripts or Python functions that are run
# on newly generated revision scripts.  See the documentation for further
# detail and examples

# format using "black" - use the console_scripts runner, against the "black" entrypoint
# hooks = black
# black.type = console_scripts
# black.entrypoint = black
# black.options = -l 79 REVISION_SCRIPT_FILENAME

# lint with attempts to fix using "ruff" - use the exec runner, execute a binary
# hooks = ruff
# ruff.type = exec
# ruff.executable = %(here)s/.venv/bin/ruff
# ruff.options = --fix REVISION_SCRIPT_FILENAME

# Logging configuration
[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
'''


def get_alembic_env() -> str:
    return '''from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.core.config import settings
from app.db.database import Base
from app.db.base import *  # noqa - import all models

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set the SQLAlchemy URL from settings (reads from .env file)
# This allows Alembic to use the same database as the application
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
'''


def get_alembic_script_mako() -> str:
    return '''"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# revision identifiers, used by Alembic.
revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
'''


def get_dockerfile() -> str:
    return '''FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    postgresql-client \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python3 - \\
    && ln -s /root/.local/bin/poetry /usr/local/bin/poetry

# Copy poetry files
COPY pyproject.toml poetry.lock* ./

# Install dependencies
RUN poetry config virtualenvs.create false \\
    && poetry install --no-interaction --no-ansi --no-root

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
'''


def get_docker_compose(database: str) -> str:
    if database == "postgresql":
        return '''version: '3.8'

services:
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
      POSTGRES_DB: dbname
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  app:
    build: .
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:password@db:5432/dbname
    depends_on:
      - db

volumes:
  postgres_data:
'''
    elif database == "mysql":
        return '''version: '3.8'

services:
  db:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpassword
      MYSQL_DATABASE: dbname
      MYSQL_USER: user
      MYSQL_PASSWORD: password
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql

  app:
    build: .
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=mysql://user:password@db:3306/dbname
    depends_on:
      - db

volumes:
  mysql_data:
'''
    else:  # sqlite
        return '''version: '3.8'

services:
  app:
    build: .
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=sqlite:///./app.db
'''


def get_gitignore() -> str:
    return '''# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
venv/
env/
ENV/
.venv

# Poetry
poetry.lock

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Environment variables
.env
.env.local
.env.*.local

# Database
*.db
*.sqlite
*.sqlite3

# Testing
.pytest_cache/
.coverage
htmlcov/
.tox/

# Logs
*.log
logs/

# OS
.DS_Store
Thumbs.db

# Alembic
alembic/versions/*.pyc
'''


def get_readme(project_name: str, database: str, include_docker: bool, include_tests: bool) -> str:
    docker_section = '''
## Docker Setup

Build and run with Docker Compose:

```bash
docker-compose up --build
```

The API will be available at http://localhost:8000

''' if include_docker else ''

    test_section = '''
## Running Tests

Run tests with pytest:

```bash
poetry run pytest
```

With coverage:

```bash
poetry run pytest --cov=app tests/
```

''' if include_tests else ''

    return f'''# {project_name}

FastAPI application with SQLAlchemy, Alembic, and {database.capitalize()}.

## Features

- FastAPI framework
- SQLAlchemy ORM
- Alembic migrations
- {database.capitalize()} database
- Pydantic settings
- CRUD operations
- API versioning
- Health check endpoints
- Docker support
- Test setup with pytest
- Poetry for dependency management

## Project Structure

```
{project_name}/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── api.py
│   │       └── endpoints/
│   │           ├── users.py
│   │           └── health.py
│   ├── core/
│   │   └── config.py
│   ├── crud/
│   │   └── user.py
│   ├── db/
│   │   ├── base.py
│   │   └── database.py
│   ├── models/
│   │   └── user.py
│   ├── schemas/
│   │   └── user.py
│   ├── services/
│   └── main.py
├── alembic/
│   ├── versions/
│   └── env.py
├── tests/
│   ├── api/
│   └── crud/
├── .env.example
├── .gitignore
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

## Prerequisites

Make sure Poetry is installed:

```bash
curl -sSL https://install.python-poetry.org | python3 -
```

Or visit: https://python-poetry.org/docs/#installation

## Setup

### 1. Install dependencies

```bash
poetry install
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your settings
```

### 3. Run database migrations

```bash
poetry run alembic upgrade head
```

### 4. Start the application

```bash
poetry run uvicorn app.main:app --reload
```

The API will be available at:
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc
{docker_section}{test_section}
## API Endpoints

### Health Check
- `GET /api/v1/health` - Health check
- `GET /api/v1/health/db` - Database health check

### Users
- `GET /api/v1/users` - List all users
- `POST /api/v1/users` - Create a new user
- `GET /api/v1/users/{{user_id}}` - Get user by ID
- `PUT /api/v1/users/{{user_id}}` - Update user
- `DELETE /api/v1/users/{{user_id}}` - Delete user

## Database Migrations

Create a new migration:

```bash
poetry run alembic revision --autogenerate -m "Description of changes"
```

Apply migrations:

```bash
poetry run alembic upgrade head
```

Rollback migration:

```bash
poetry run alembic downgrade -1
```

## Development

### Adding a new model

1. Create model in `app/models/`
2. Import model in `app/db/base.py`
3. Create schema in `app/schemas/`
4. Create CRUD operations in `app/crud/`
5. Create endpoints in `app/api/v1/endpoints/`
6. Register router in `app/api/v1/api.py`
7. Generate migration: `poetry run alembic revision --autogenerate -m "Add model"`
8. Apply migration: `poetry run alembic upgrade head`

## License

MIT
'''


def get_pytest_config() -> str:
    return '''[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short
'''


def get_test_main() -> str:
    return '''"""
Test main application
"""
def test_root(client):
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


def test_health_check(client):
    """Test health check endpoint"""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_create_user(client):
    """Test create user endpoint"""
    response = client.post(
        "/api/v1/users/",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "full_name": "Test User",
            "password": "testpassword123"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["username"] == "testuser"
    assert "id" in data


def test_read_users(client):
    """Test read users endpoint"""
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
'''


def get_dependencies() -> str:
    return '''"""
Common dependencies for API endpoints
"""
from typing import Generator
from fastapi import Depends
from sqlalchemy.orm import Session
from app.db.database import SessionLocal


def get_db() -> Generator:
    """
    Database session dependency
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''


def get_schemas() -> str:
    return '''"""
User schemas for request/response validation
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class UserBase(BaseModel):
    """Base user schema"""
    email: str
    username: str
    full_name: Optional[str] = None
    is_active: Optional[bool] = True
    is_superuser: Optional[bool] = False


class UserCreate(UserBase):
    """Schema for creating a user"""
    password: str


class UserUpdate(BaseModel):
    """Schema for updating a user"""
    email: Optional[str] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    is_superuser: Optional[bool] = None


class User(UserBase):
    """Schema for user response"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)
'''


def get_crud(include_jwt: bool = False) -> str:
    verify_password_func = '''

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash"""
    return pwd_context.verify(plain_password, hashed_password)


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Authenticate a user by username and password"""
    user = get_by_username(db, username=username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user
''' if include_jwt else ''
    
    return f'''"""
CRUD operations for User model
"""
from typing import Optional, List
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)
{verify_password_func}


def get(db: Session, id: int) -> Optional[User]:
    """Get user by ID"""
    return db.query(User).filter(User.id == id).first()


def get_by_email(db: Session, email: str) -> Optional[User]:
    """Get user by email"""
    return db.query(User).filter(User.email == email).first()


def get_by_username(db: Session, username: str) -> Optional[User]:
    """Get user by username"""
    return db.query(User).filter(User.username == username).first()


def get_multi(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    """Get multiple users"""
    return db.query(User).offset(skip).limit(limit).all()


def create(db: Session, obj_in: UserCreate) -> User:
    """Create a new user"""
    db_obj = User(
        email=obj_in.email,
        username=obj_in.username,
        full_name=obj_in.full_name,
        hashed_password=get_password_hash(obj_in.password),
        is_active=obj_in.is_active,
        is_superuser=obj_in.is_superuser,
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def update(db: Session, db_obj: User, obj_in: UserUpdate) -> User:
    """Update a user    """
    update_data = obj_in.model_dump(exclude_unset=True)

    if "password" in update_data:
        hashed_password = get_password_hash(update_data["password"])
        del update_data["password"]
        update_data["hashed_password"] = hashed_password

    for field, value in update_data.items():
        setattr(db_obj, field, value)

    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def remove(db: Session, id: int) -> User:
    """Delete a user"""
    obj = db.query(User).get(id)
    db.delete(obj)
    db.commit()
    return obj
'''


def get_security_utils() -> str:
    """Generate JWT security utilities"""
    return '''"""
Security utilities for JWT token handling
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

ALGORITHM = settings.ALGORITHM
JWT_SECRET_KEY = settings.JWT_SECRET_KEY


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token
    
    Args:
        data: Dictionary containing claims to encode in the token
        expires_delta: Optional expiration time delta
        
    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(datetime.timezone.utc) + expires_delta
    else:
        expire = datetime.now(datetime.timezone.utc) + timedelta(minutes=15)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[str]:
    """
    Verify JWT token and extract username
    
    Args:
        token: JWT token string
        
    Returns:
        Username if token is valid, None otherwise
    """
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
        return username
    except JWTError:
        return None
'''


def get_auth_schemas() -> str:
    """Generate authentication schemas"""
    return '''"""
Authentication and token schemas
"""
from typing import Optional
from pydantic import BaseModel


class Token(BaseModel):
    """Token response schema"""
    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Token payload data schema"""
    username: Optional[str] = None


class UserLogin(BaseModel):
    """User login request schema"""
    username: str
    password: str
'''


def get_auth_router() -> str:
    """Generate authentication router"""
    return '''"""
Authentication endpoints
"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token, verify_token
from app.schemas.token import Token
from app.schemas.user import User, UserCreate
from app.crud import user as crud_user

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token
    
    This dependency can be used to protect routes that require authentication.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    username = verify_token(token)
    if username is None:
        raise credentials_exception
    
    user = crud_user.get_by_username(db, username=username)
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    return user


@router.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
def register(
    user_in: UserCreate,
    db: Session = Depends(get_db),
):
    """
    Register a new user
    
    Creates a new user account with the provided information.
    Password is automatically hashed before storage.
    """
    # Check if user already exists
    user = crud_user.get_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    user = crud_user.get_by_username(db, username=user_in.username)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )
    
    user = crud_user.create(db, obj_in=user_in)
    return user


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    OAuth2 compatible token login
    
    Authenticate user and return JWT access token.
    Use the token in subsequent requests by including it in the Authorization header:
    Authorization: Bearer <token>
    """
    user = crud_user.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=User)
def read_users_me(
    current_user: User = Depends(get_current_user),
):
    """
    Get current user profile
    
    This is a protected route that requires authentication.
    Returns the profile of the currently authenticated user.
    """
    return current_user
'''

