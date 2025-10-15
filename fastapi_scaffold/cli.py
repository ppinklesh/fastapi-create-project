"""CLI for FastAPI project scaffolding"""
import typer
import subprocess
import sys
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from .generator import ProjectGenerator
from . import __version__, __author__


def get_python_version() -> str:
    """Get current Python version as ^Major.Minor format"""
    version_info = sys.version_info
    return f"^{version_info.major}.{version_info.minor}"


def version_callback(value: bool):
    """Print version and exit"""
    if value:
        typer.echo(f"fastapi-create-project {__version__}")
        raise typer.Exit()


app = typer.Typer(
    help="FastAPI Project Scaffolding Tool - Complete Automated Setup",
    no_args_is_help=False
)
console = Console()


def run_command(cmd: str, cwd: Path = None, description: str = ""):
    """Run a shell command and display output"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True
        )
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        console.print(f"[red]Error in {description}:[/red]")
        console.print(e.stderr)
        return False


def create_project_impl(
    project_name: str = None,
    path: str = ".",
    include_docker: bool = None,
    include_tests: bool = None,
    include_jwt: bool = None,
    database: str = None,
    developer_name: str = None,
    developer_email: str = None,
    auto_setup: bool = True,
):
    """Implementation of project creation with full automation"""
    
    # Welcome banner
    console.print(Panel.fit(
        "[bold cyan]🚀 FastAPI Project Generator[/bold cyan]\n"
        "[dim]Automated scaffolding with virtual environment setup[/dim]",
        border_style="cyan"
    ))
    console.print()
    
    # Collect project information
    if project_name is None:
        project_name = Prompt.ask(
            "[bold yellow]Project name[/bold yellow]",
            default="fastapi-project"
        )
    
    if developer_name is None:
        developer_name = Prompt.ask(
            "[bold yellow]Developer name[/bold yellow] (optional)",
            default="Your Name"
        )
    
    if developer_email is None:
        developer_email = Prompt.ask(
            "[bold yellow]Developer email[/bold yellow] (optional)",
            default="your.email@example.com"
        )
    
    console.print()
    
    # Set database to SQLite (user can change in .env later)
    if database is None:
        database = "sqlite"
        console.print(
            "[dim]Database: SQLite (you can change to PostgreSQL/MySQL in .env)[/dim]\n"
        )
    
    # Optional features
    if include_docker is None:
        include_docker = Confirm.ask(
            "\n[bold yellow]Include Docker configuration?[/bold yellow]",
            default=False
        )
    
    if include_tests is None:
        include_tests = Confirm.ask(
            "[bold yellow]Include test setup (pytest)?[/bold yellow]",
            default=False
        )
    
    # JWT Authentication
    if include_jwt is None:
        include_jwt = Confirm.ask(
            "[bold yellow]Include JWT authentication?[/bold yellow] "
            "(Login, token generation, protected routes)",
            default=False
        )
    
    # Get Python version
    python_ver = get_python_version()
    
    # Summary
    console.print()
    console.print(Panel.fit(
        f"[bold green]Project Configuration:[/bold green]\n\n"
        f"[cyan]Name:[/cyan] {project_name}\n"
        f"[cyan]Developer:[/cyan] {developer_name} <{developer_email}>\n"
        f"[cyan]Python:[/cyan] {python_ver}\n"
        f"[cyan]Database:[/cyan] {database}\n"
        f"[cyan]Docker:[/cyan] {'Yes' if include_docker else 'No'}\n"
        f"[cyan]Tests:[/cyan] {'Yes' if include_tests else 'No'}\n"
        f"[cyan]JWT Auth:[/cyan] {'Yes' if include_jwt else 'No'}",
        border_style="green"
    ))
    console.print()
    
    project_path = Path(path) / project_name
    
    if project_path.exists():
        console.print(
            f"[bold red]❌ Error:[/bold red] Directory '{project_name}' "
            "already exists!"
        )
        raise typer.Exit(code=1)
    
    # Step 1: Generate project structure
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(
            "[cyan]Generating project structure...", total=None
        )
        
        generator = ProjectGenerator(
            project_name=project_name,
            project_path=project_path,
            include_docker=include_docker,
            include_tests=include_tests,
            include_jwt=include_jwt,
            database=database,
            developer_name=developer_name,
            developer_email=developer_email,
            python_version=get_python_version(),
        )
        
        generator.generate()
        progress.update(task, completed=True)
    
    console.print("[bold green]✓[/bold green] Project structure created\n")
    
    if not auto_setup:
        console.print(f"\n[bold cyan]Manual setup steps:[/bold cyan]")
        console.print(f"  1. cd {project_name}")
        console.print(f"  2. python -m venv venv")
        console.print(f"  3. source venv/bin/activate")
        console.print(f"  4. pip install poetry")
        console.print(f"  5. poetry install")
        console.print(f"  6. poetry run alembic upgrade head")
        console.print(f"  7. poetry run uvicorn app.main:app --reload\n")
        return
    
    # Step 2: Create virtual environment
    console.print("[bold cyan]Step 2:[/bold cyan] Creating virtual environment...")
    if run_command(
        f"{sys.executable} -m venv venv",
        cwd=project_path,
        description="venv creation"
    ):
        console.print("[bold green]✓[/bold green] Virtual environment created\n")
    else:
        console.print("[bold red]✗[/bold red] Failed to create virtual environment\n")
        raise typer.Exit(code=1)
    
    # Determine venv python path (use absolute path)
    venv_python = (project_path / "venv" / "bin" / "python").resolve()
    if not venv_python.exists():
        venv_python = (project_path / "venv" / "Scripts" / "python.exe").resolve()
    
    if not venv_python.exists():
        console.print(
            f"[bold red]✗[/bold red] Virtual environment Python not found at: {venv_python}\n"
        )
        raise typer.Exit(code=1)
    
    # Step 3: Install Poetry
    console.print("[bold cyan]Step 3:[/bold cyan] Installing Poetry in virtual environment...")
    if run_command(
        f'"{venv_python}" -m pip install --upgrade pip poetry -q',
        cwd=project_path,
        description="Poetry installation"
    ):
        console.print("[bold green]✓[/bold green] Poetry installed\n")
    else:
        console.print("[bold red]✗[/bold red] Failed to install Poetry\n")
        raise typer.Exit(code=1)
    
    # Step 4: Create .env file
    console.print("[bold cyan]Step 4:[/bold cyan] Creating environment files...")
    env_example = project_path / ".env.example"
    env_file = project_path / ".env"
    if env_example.exists():
        import shutil
        shutil.copy(env_example, env_file)
        console.print("[bold green]✓[/bold green] .env file created from template\n")
    
    # Determine poetry path
    venv_poetry = (project_path / "venv" / "bin" / "poetry").resolve()
    if not venv_poetry.exists():
        venv_poetry = (project_path / "venv" / "Scripts" / "poetry.exe").resolve()
    
    if not venv_poetry.exists():
        venv_poetry_cmd = f'"{venv_python}" -m poetry'
    else:
        venv_poetry_cmd = f'"{venv_poetry}"'
    
    # Step 5: Add core dependencies with Poetry
    console.print("[bold cyan]Step 5:[/bold cyan] Adding dependencies (Poetry will pick latest versions)...")
    
    # Determine database driver
    db_driver = {
        "postgresql": "psycopg2-binary",
        "mysql": "pymysql",
        "sqlite": None,
    }.get(database)
    
    # Core dependencies
    core_deps = [
        "fastapi[standard]",
        "sqlalchemy",
        "alembic",
        "pydantic",
        "pydantic-settings",
        "python-jose[cryptography]",
        "passlib[argon2]",
        "python-multipart",
        "python-dotenv",
    ]
    
    if db_driver:
        core_deps.append(db_driver)
    
    # Add dependencies
    deps_str = " ".join(core_deps)
    if run_command(
        f'{venv_poetry_cmd} add {deps_str}',
        cwd=project_path,
        description="Adding core dependencies"
    ):
        console.print("[bold green]✓[/bold green] Core dependencies added\n")
    else:
        console.print("[bold red]✗[/bold red] Failed to add dependencies\n")
        raise typer.Exit(code=1)
    
    # Add test dependencies if requested
    if include_tests:
        console.print("[bold cyan]Step 5b:[/bold cyan] Adding test dependencies...")
        if run_command(
            f'{venv_poetry_cmd} add --group test pytest pytest-cov httpx',
            cwd=project_path,
            description="Adding test dependencies"
        ):
            console.print("[bold green]✓[/bold green] Test dependencies added\n")
        else:
            console.print("[bold yellow]⚠[/bold yellow] Test dependencies had issues\n")
    
    # Step 5c: Run poetry install to ensure everything is installed
    console.print("[bold cyan]Step 5c:[/bold cyan] Running poetry install...")
    if run_command(
        f'{venv_poetry_cmd} install',
        cwd=project_path,
        description="Poetry install"
    ):
        console.print("[bold green]✓[/bold green] All dependencies installed\n")
    else:
        console.print("[bold yellow]⚠[/bold yellow] Poetry install had issues\n")
    
    # Step 5d: Run poetry update to get latest compatible versions
    console.print("[bold cyan]Step 5d:[/bold cyan] Updating to latest compatible versions...")
    if run_command(
        f'{venv_poetry_cmd} update',
        cwd=project_path,
        description="Poetry update"
    ):
        console.print("[bold green]✓[/bold green] Dependencies updated to latest versions\n")
    else:
        console.print("[bold yellow]⚠[/bold yellow] Poetry update had issues\n")
    
    # Step 6: Run database migrations
    console.print("[bold cyan]Step 6:[/bold cyan] Initializing database...")
    if run_command(
        f"{venv_poetry_cmd} run alembic upgrade head",
        cwd=project_path,
        description="Database migration"
    ):
        console.print("[bold green]✓[/bold green] Database initialized\n")
    else:
        console.print("[bold yellow]⚠[/bold yellow] Database initialization skipped (run manually)\n")
    
    # Success message
    console.print()
    console.print(Panel.fit(
        f"[bold green]🎉 Project '{project_name}' is ready![/bold green]\n\n"
        f"[bold red]⚠ IMPORTANT: Always use 'poetry install' before commands![/bold red]\n\n"
        f"[cyan]To start the server:[/cyan]\n\n"
        f"  [bold yellow]cd {project_name}[/bold yellow]\n"
        f"  [bold yellow]source venv/bin/activate[/bold yellow]\n"
        f"  [bold yellow]poetry run uvicorn app.main:app --reload[/bold yellow]\n\n"
        f"[cyan]Copy-paste this one-liner:[/cyan]\n"
        f"  [bold white on blue]cd {project_name} && source venv/bin/activate && "
        f"poetry run uvicorn app.main:app --reload[/bold white on blue]\n\n"
        f"[cyan]Other commands:[/cyan]\n"
        f"  poetry run alembic revision --autogenerate -m \"message\"\n"
        f"  poetry run pytest\n"
        f"  poetry show  # View installed packages\n\n"
        f"[cyan]API Documentation:[/cyan]\n"
        f"  http://localhost:8000/docs\n"
        f"  http://localhost:8000/redoc\n\n"
        f"[dim]All dependencies installed with latest compatible versions[/dim]",
        border_style="green",
        title="✨ Setup Complete"
    ))
    console.print()


@app.callback(invoke_without_command=True)
def main_callback(
    ctx: typer.Context,
    project_name: str = typer.Argument(
        None, help="Name of the project (will prompt if not provided)"
    ),
    version: bool = typer.Option(
        None, "--version", "-V",
        help="Show version and exit",
        callback=version_callback,
        is_eager=True
    ),
    path: str = typer.Option(
        ".", "--path", help="Path where to create the project"
    ),
    database: str = typer.Option(
        None, "--database", "-d",
        help="Database type (postgresql, mysql, sqlite)"
    ),
    include_docker: bool = typer.Option(
        None, "--docker/--no-docker",
        help="Include Docker configuration"
    ),
    include_tests: bool = typer.Option(
        None, "--tests/--no-tests",
        help="Include test setup"
    ),
    include_jwt: bool = typer.Option(
        None, "--jwt/--no-jwt",
        help="Include JWT authentication (login, tokens, protected routes)"
    ),
    developer_name: str = typer.Option(
        None, "--name", help="Developer name"
    ),
    developer_email: str = typer.Option(
        None, "--email", help="Developer email"
    ),
    no_auto_setup: bool = typer.Option(
        False, "--no-auto-setup",
        help="Skip automatic venv/poetry setup"
    ),
):
    """
    FastAPI Project Generator - Create production-ready FastAPI projects
    
    Just run 'fastapi-create-project' and answer the prompts!
    
    The tool will automatically:
      1. Ask for project details
      2. Generate project scaffolding
      3. Create virtual environment
      4. Install Poetry
      5. Install all dependencies (latest versions)
      6. Create .env file
      7. Initialize database
    
    Examples:
      fastapi-create-project                    # Full interactive mode
      fastapi-create-project my-api             # Provide name, ask for rest
      fastapi-create-project my-api -d sqlite --no-docker --no-tests --no-jwt
    """
    if ctx.invoked_subcommand is None:
        create_project_impl(
            project_name=project_name,
            path=path,
            include_docker=include_docker,
            include_tests=include_tests,
            include_jwt=include_jwt,
            database=database,
            developer_name=developer_name,
            developer_email=developer_email,
            auto_setup=not no_auto_setup,
        )


def main():
    """Entry point for the CLI"""
    app()


if __name__ == "__main__":
    main()

