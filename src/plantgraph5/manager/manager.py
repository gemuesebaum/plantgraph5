from pathlib import Path
from contextlib import contextmanager
from typing import Generator, Optional
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from plantgraph5.constants import (
    PATH_PROJECT_ROOT, 
    MYSQL_CONN_STR, 
    PATH_ETHNOBOT_V1_DB
)



DB_REGISTRY = {
    "ethnobot": PATH_PROJECT_ROOT / "db" / "ethnobot_v1.db",
    "brenda": PATH_PROJECT_ROOT / "db" / "brenda.db",
    "chebi": PATH_PROJECT_ROOT / "db" / "chebi.db",
    "wcvp": PATH_PROJECT_ROOT / "db" / "wcvp.db",
    "cmaup": PATH_PROJECT_ROOT / "db" / "cmaup.db",
    "taxtree": PATH_PROJECT_ROOT / "db" / "taxtree.db"
    }




class DBManager:
    """
    Central manager for database connections.
    """
    def __init__(self, 
                 connection_str: Optional[str] = MYSQL_CONN_STR, 
                 engine: Optional[Engine] = None):
        if engine:
            self.engine = engine
        else:
            # Default to ethnobot if no string provided, or use provided string
            if not connection_str:
                # Fallback to the default defined in constants or the ethnobot path
                connection_str = "mysql:///plantgraph5.db"
            
            self.engine = create_engine(connection_str, echo=False)
        
        self.SessionLocal = sessionmaker(bind=self.engine,
                                         autoflush=,
                                         autocommit=False,
                                         future = True)

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Context manager for transactional scope.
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


