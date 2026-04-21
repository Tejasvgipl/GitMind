import os
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_URL = f"sqlite:///{BASE_DIR / 'gitmind.db'}"


def load_env_file():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env_file()


def resolve_database_url():
    raw = os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL).strip()
    if raw.startswith("postgres://"):
        return raw.replace("postgres://", "postgresql://", 1)
    return raw


DATABASE_URL = resolve_database_url()
IS_SQLITE = DATABASE_URL.startswith("sqlite")

engine_kwargs = {"pool_pre_ping": True}
if IS_SQLITE:
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def _add_column_if_missing(connection, inspector, table_name: str, column_name: str, ddl: str):
    existing = {column["name"] for column in inspector.get_columns(table_name)}
    if column_name not in existing:
        connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {ddl}"))


def ensure_schema():
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())

    with engine.begin() as connection:
        if "repos" in table_names:
            _add_column_if_missing(connection, inspector, "repos", "user_repo_title", "user_repo_title TEXT")
            _add_column_if_missing(connection, inspector, "repos", "user_overview", "user_overview TEXT")
            _add_column_if_missing(connection, inspector, "repos", "user_purpose", "user_purpose TEXT")
            _add_column_if_missing(connection, inspector, "repos", "is_private", "is_private INTEGER NOT NULL DEFAULT 0")
            _add_column_if_missing(connection, inspector, "repos", "owner_user_id", "owner_user_id INTEGER")
            _add_column_if_missing(
                connection,
                inspector,
                "repos",
                "user_architecture_summary",
                "user_architecture_summary TEXT",
            )

        if "code_files" in table_names:
            _add_column_if_missing(connection, inspector, "code_files", "user_summary", "user_summary TEXT")

        if "users" in table_names:
            _add_column_if_missing(connection, inspector, "users", "github_login", "github_login VARCHAR")
            _add_column_if_missing(connection, inspector, "users", "github_access_token", "github_access_token TEXT")
