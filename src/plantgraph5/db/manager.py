from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from plantgraph5.constants import PATH_DATA_FOLDER, MYSQL_CONN_STR


# Mapping from logical DB names to their canonical local paths. Used by importer and other manager code.
# Note: these are all SQLite files, which are then staged to MySQL with raw_{source}__{table} names.
DB_REGISTRY = {
    "ethnobot": PATH_DATA_FOLDER / "ethnobot.db",
    "brenda": PATH_DATA_FOLDER / "brenda.db",
    "chebi": PATH_DATA_FOLDER / "chebi.db",
    "wcvp": PATH_DATA_FOLDER / "wcvp.db",
    "cmaup": PATH_DATA_FOLDER/ "cmaup.db",
    "taxtree": PATH_DATA_FOLDER / "taxtree.db",
    "go": PATH_DATA_FOLDER / "go_terms.db",
}

class DBManager:
    """Central manager for database connections (MySQL target)."""

    def __init__(self, connection_str: Optional[str] = MYSQL_CONN_STR, engine: Optional[Engine] = None):
        self.engine = engine or create_engine(
            connection_str,
            echo=False,
            pool_pre_ping=True,
            future=True,
        )
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            autoflush=True,
            autocommit=False,
            future=True,
        )

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """ Context manager to get a SQLAlchemy session. Commits if successful, rolls back if an exception occurs.
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_engine(self) -> Engine:
        return self.engine

    def ping(self) -> None:
        """Simple method to test if the connection to the database is working.
        """
        with self.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
