import urllib.request
from pathlib import Path
from typing import Optional, Iterable
import sqlite3

from sqlalchemy import Engine
from plantgraph5.constants import ETHNOBOT_V1_URL, PATH_ETHNOBOT_V1_DB, PATH_DB_FOLDER
from plantgraph5.manager.manager import DBManager, DB_REGISTRY
from plantgraph5.ethnobot_v1.models import Base


class DBImporter:
    """
    Handles database initialization, schema creation, and raw file downloads.
    """
    def __init__(self, db_manager: Optional[DBManager] = None):
        self.db_manager = db_manager or DBManager()

    def download_ethnobot_db(self, force: bool = False) -> Path:
        """
        Downloads the pre-populated sqlite database if it doesn't exist.
        """
        if not PATH_DB_FOLDER.exists():
            PATH_DB_FOLDER.mkdir(parents=True, exist_ok=True)

        if force or not PATH_ETHNOBOT_V1_DB.exists(): # force option allows redownloading if needed
            print(f"Downloading Ethnobot DB from {ETHNOBOT_V1_URL}...")
            urllib.request.urlretrieve(url=ETHNOBOT_V1_URL, filename=PATH_ETHNOBOT_V1_DB)
            print(f"Database saved to {PATH_ETHNOBOT_V1_DB}")
        else:
            print(f"Database already exists at {PATH_ETHNOBOT_V1_DB}")
        
        return PATH_ETHNOBOT_V1_DB

    def init_schema(self) -> None:
        """
        Creates tables based on the SQLAlchemy models if they don't exist.
        Useful if we want to build the DB from scratch instead of downloading it.
        """
        print("Initializing database schema...")
        # valid_engine check ensures we are connected
        Base.metadata.create_all(self.db_manager.engine)
        print("Schema initialized.")

    def reset_schema(self) -> None:
        """
        DROPS all tables and recreates them. DANGEROUS.
        """
        print("Dropping all tables...")
        Base.metadata.drop_all(self.db_manager.engine)
        self.init_schema()

    def _set_fk_checks(self, enabled: bool) -> None:

        """Enables or disables foreign key constraint checking

        1 -> enable, 0 -> disable
        During bulk inserts, disabling FK checks makes loading faster and avoids ordering issues

        """ 
        with self.db_manager.get_engine().begin() as conn:
            conn.execute(text(f"SET SESSION FOREIGN_KEY_CHECKS={1 if enabled else 0}"))

    def _iter_source_tables(self) -> Iterable[tuple[str, Path]]:
        # DB_REGISTRY currently lists the SQLite sources [file:55]
        for source_name, path in DB_REGISTRY.items():
            yield source_name, path

    def load_sqlite_db_into_mysql(self, sqlite_path: Path, chunksize: int = 50_000) -> None:
        """
        Loads only tables that exist in BOTH:
        - SQLite file (source)
        - SQLAlchemy Base.metadata (target schema)
        and migrates them to the MySQL database in batches. 
        This ensures we only load relevant data and avoid issues with missing tables or mismatched schemas.
        """
        engine = self.db_manager.get_engine()
        target_tables = set(Base.metadata.tables.keys())  # includes association tables

        with sqlite3.connect(sqlite_path) as con:
            cur = con.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
            sqlite_tables = {row[0] for row in cur.fetchall()}

            common = sorted(target_tables.intersection(sqlite_tables))
            for tname in common:
                df_iter = pd.read_sql_query(f"SELECT * FROM {tname}", con, chunksize=chunksize)
                first = True
                for chunk in df_iter:
                    chunk.to_sql(
                        tname,
                        engine,
                        if_exists=("append"),   # schema already created; deterministic comes from reset
                        index=False,
                        method="multi",
                    )
                    first = False