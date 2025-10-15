"""Project generator for FastAPI scaffolding"""
import secrets
from pathlib import Path
from .templates import (
    get_main_app,
    get_settings,
    get_database,
    get_base_model,
    get_user_model,
    get_user_router,
    get_health_router,
    get_pyproject_toml,
    get_env_example,
    get_alembic_ini,
    get_alembic_env,
    get_alembic_script_mako,
    get_dockerfile,
    get_docker_compose,
    get_gitignore,
    get_readme,
    get_pytest_config,
    get_test_main,
    get_dependencies,
    get_schemas,
    get_crud,
    get_auth_router,
    get_auth_schemas,
    get_security_utils,
)


class ProjectGenerator:
    """Generates a complete FastAPI project structure"""
    
    def __init__(
        self,
        project_name: str,
        project_path: Path,
        include_docker: bool = True,
        include_tests: bool = True,
        include_jwt: bool = True,
        database: str = "postgresql",
        developer_name: str = "Your Name",
        developer_email: str = "your.email@example.com",
        python_version: str = "^3.9",
    ):
        self.project_name = project_name
        self.project_path = project_path
        self.include_docker = include_docker
        self.include_tests = include_tests
        self.include_jwt = include_jwt
        self.database = database
        self.developer_name = developer_name
        self.developer_email = developer_email
        self.python_version = python_version
    
    def generate(self):
        """Generate the complete project structure"""
        # Create base directories
        self._create_directory_structure()
        
        # Generate core application files
        self._generate_app_files()
        
        # Generate database and models
        self._generate_database_files()
        
        # Generate API routers
        self._generate_api_files()
        
        # Generate Alembic configuration
        self._generate_alembic_files()
        
        # Generate configuration files
        self._generate_config_files()
        
        # Generate Docker files if requested
        if self.include_docker:
            self._generate_docker_files()
        
        # Generate test files if requested
        if self.include_tests:
            self._generate_test_files()
        
        # Generate documentation
        self._generate_docs()
    
    def _create_directory_structure(self):
        """Create the project directory structure"""
        directories = [
            "app",
            "app/api",
            "app/api/v1",
            "app/api/v1/endpoints",
            "app/core",
            "app/db",
            "app/models",
            "app/schemas",
            "app/crud",
            "app/services",
            "alembic",
            "alembic/versions",
        ]
        
        if self.include_tests:
            directories.extend([
                "tests",
                "tests/api",
                "tests/crud",
            ])
        
        for directory in directories:
            (self.project_path / directory).mkdir(parents=True, exist_ok=True)
            # Create __init__.py for Python packages
            if directory.startswith("app") or directory.startswith("tests"):
                (self.project_path / directory / "__init__.py").touch()
    
    def _generate_app_files(self):
        """Generate main application files"""
        # Main application
        self._write_file("app/main.py", get_main_app(self.project_name))
        
        # Core dependencies
        self._write_file("app/api/deps.py", get_dependencies())
    
    def _generate_database_files(self):
        """Generate database configuration and models"""
        # Database configuration
        self._write_file("app/db/database.py", get_database(self.database))
        self._write_file("app/db/base.py", get_base_model())
        
        # Models
        self._write_file("app/models/user.py", get_user_model())
    
    def _generate_api_files(self):
        """Generate API routers and endpoints"""
        # API router
        auth_import = ", auth" if self.include_jwt else ""
        auth_router = (
            "\napi_router.include_router("
            "auth.router, prefix=\"/auth\", tags=[\"auth\"])"
        ) if self.include_jwt else ""
        
        api_content = (
            "from fastapi import APIRouter\n"
            f"from app.api.v1.endpoints import users, health{auth_import}\n\n"
            "api_router = APIRouter()\n\n"
            "api_router.include_router(health.router, tags=[\"health\"])\n"
            "api_router.include_router("
            f"users.router, prefix=\"/users\", tags=[\"users\"]){auth_router}\n"
        )
        self._write_file("app/api/v1/api.py", api_content)
        
        # Endpoints
        self._write_file("app/api/v1/endpoints/health.py", get_health_router())
        self._write_file(
            "app/api/v1/endpoints/users.py",
            get_user_router(self.include_jwt)
        )
        
        # JWT Authentication endpoints
        if self.include_jwt:
            self._write_file(
                "app/api/v1/endpoints/auth.py", get_auth_router()
            )
            self._write_file("app/core/security.py", get_security_utils())
            self._write_file("app/schemas/token.py", get_auth_schemas())
        
        # Schemas
        self._write_file("app/schemas/user.py", get_schemas())
        
        # CRUD operations
        self._write_file("app/crud/user.py", get_crud(self.include_jwt))
    
    def _generate_alembic_files(self):
        """Generate Alembic migration configuration"""
        self._write_file("alembic.ini", get_alembic_ini(self.database))
        self._write_file("alembic/env.py", get_alembic_env())
        self._write_file(
            "alembic/script.py.mako", get_alembic_script_mako()
        )
        readme_text = "Generic single-database configuration for Alembic."
        self._write_file("alembic/README", readme_text)
    
    def _generate_config_files(self):
        """Generate configuration files"""
        # Generate a unique SECRET_KEY for this project
        secret_key = secrets.token_urlsafe(32)
        
        self._write_file("app/core/config.py", get_settings(self.database))
        self._write_file(
            "pyproject.toml",
            get_pyproject_toml(
                self.project_name,
                self.developer_name,
                self.developer_email,
                self.python_version
            )
        )
        self._write_file(
            ".env.example",
            get_env_example(self.database, secret_key)
        )
        self._write_file(".gitignore", get_gitignore())
    
    def _generate_docker_files(self):
        """Generate Docker configuration files"""
        self._write_file("Dockerfile", get_dockerfile())
        self._write_file(
            "docker-compose.yml", get_docker_compose(self.database)
        )
    
    def _generate_test_files(self):
        """Generate test configuration and sample tests"""
        self._write_file("pytest.ini", get_pytest_config())
        self._write_file("tests/conftest.py", """import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.database import Base, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
""")
        self._write_file("tests/test_main.py", get_test_main())
    
    def _generate_docs(self):
        """Generate documentation files"""
        self._write_file("README.md", get_readme(
            self.project_name,
            self.database,
            self.include_docker,
            self.include_tests
        ))
    
    def _write_file(self, relative_path: str, content: str):
        """Write content to a file"""
        file_path = self.project_path / relative_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content)

