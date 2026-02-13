import urllib.request
from pathlib import Path
from typing import Optional

from sqlalchemy import Engine
from plantgraph5.constants import ETHNOBOT_V1_URL, PATH_ETHNOBOT_V1_DB, PATH_DB_FOLDER
from plantgraph5.manager.manager import DBManager
from plantgraph5.ethnobot_v1.models import Base


class DbImporter:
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

        if force or not PATH_ETHNOBOT_V1_DB.exists():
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

