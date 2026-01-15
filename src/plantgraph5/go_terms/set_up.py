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
            
            
    