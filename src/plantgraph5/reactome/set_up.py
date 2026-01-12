"""
Function for converting the reactome data (in form of a .sql file) into an sqllite/mysql db that is queryable via sqlalchemy
"""


from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker
import plantgraph5.constants as c
import urllib.request
import gzip
import shutil
from pathlib import Path
from neo4j import GraphDatabase


class ReactomeDbCreator:
    
    def __init__(self,
                 engine: Engine = None,
                 url: str = c.REACTOME_DB_URL,
                 data_dir: Path|str = c.PATH_DATA_FOLDER):
        self.url = url
        self.data_dir = Path(data_dir)
        self.path_unpacked = self.data_dir / "gk_current.sql"
        
        self.path_zip = self.data_dir / "gk_current.sql.zip"
        
        if engine is None:
            engine = create_engine(f"sqlite:///{c.PATH_REACTOME_DB}")
            
        self.engine = engine
        self.Session = sessionmaker(self.engine)
    
    
    def download(self):
        
        if not self.path_zip.exists():
            print("Downloading data...")
            urllib.request.urlretrieve(self.url, self.path_zip)
            print("Download finished!")
        
        
        with gzip.open(self.path_zip, "rb") as f_in:
            with open(self.path_unpacked, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        self.path_zip.unlink(missing_ok=True)
        
        


class TurtleCreatorGO:
    
    def __init__(self,
                 uri = c.URI_NEO4J,
                 auth = c.AUTH_NEO4J):

        self.uri = uri
        self.auth = auth
        self.driver = GraphDatabase.driver(uri, auth=self.auth)
        
        
        
    def get_go_identifiers(self):
        
        with self.driver.session() as session:
            
            query = """
            MATCH (n:XrefGo) RETURN n.uri
            """
            
            go_references = []
            
            
    