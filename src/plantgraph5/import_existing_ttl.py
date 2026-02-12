from dataclasses import dataclass
from urllib.request import urlretrieve
from rdflib.graph import Graph
import zipfile
from tqdm import tqdm
import os
from typing import LiteralString, cast
from neo4j import GraphDatabase
from rdflib_neo4j import HANDLE_VOCAB_URI_STRATEGY, Neo4jStore, Neo4jStoreConfig
from pathlib import Path
import plantgraph5.constants as c

import subprocess

@dataclass
class Dataset:
    URL_SCHEMA = "https://owncloud.scai.fraunhofer.de/s/{}/download"
    DOWNLOAD_FOLDER = str(c.PATH_TURTLES_FOLDER)
    url_id: str
    basic_label: str

    @property
    def download_url(self) -> str:
        return self.URL_SCHEMA.format(self.url_id)

    @property
    def download_path(self) -> str:
        return os.path.join(self.DOWNLOAD_FOLDER, f"{self.basic_label}.zip")

    def download(self):
        os.makedirs(self.DOWNLOAD_FOLDER, exist_ok=True)
        if not os.path.exists(self.download_path):
            urlretrieve(self.download_url, download_path := self.download_path)
            
            
            
class Neo4jImporter:

    def __init__(
        self,
        uri: str,
        user: str,
        password: str,
    ) -> None:

        self.neo4j_uri = uri
        self.neo4j_user = user
        self.neo4j_pwd = password

        self.driver = GraphDatabase.driver(
            self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_pwd)
        )
        
        
        
    # Old function of Christian with which he imported the files before
    # we switched to the biokb library import  
    def import_turtle_zip(self, path_ttl_file: str, delete_lablel: str):
        """Import turtle files from a zip file into Neo4J.
        Args:
            path_ttl_file (str): Path to the zip file containing turtle files.
        """
        self._delete_nodes_with_label(delete_lablel)
        with zipfile.ZipFile(path_ttl_file, "r") as z:
            turtle_file_names = [x for x in z.namelist() if x.endswith(".ttl")]
            with tqdm(turtle_file_names) as pbar:
                for turtle_file_name in pbar:
                    pbar.set_description(f"Processing {turtle_file_name}")
                    with z.open(turtle_file_name) as file_io:
                        self._neo4j_db.parse(file_io, format="ttl")
                        
    
    # Old function of Christian with which he imported the files before
    # we switched to the biokb library import          
    def import_turtle_zip(self, path_zip_file: str, delete_lablel: str):
        """Import turtle files from a zip file into Neo4J.
        Args:
            path_ttl_file (str): Path to the zip file containing turtle files.
        """
        self._delete_nodes_with_label(delete_lablel)
        with zipfile.ZipFile(path_zip_file, "r") as z:
            turtle_file_names = [x for x in z.namelist() if x.endswith(".ttl")]
            with tqdm(turtle_file_names) as pbar:
                for turtle_file_name in pbar:
                    pbar.set_description(f"Processing {turtle_file_name}")
                    with z.open(turtle_file_name) as file_io:
                        self._neo4j_db.parse(file_io, format="ttl")
                        
                        
    # Function to import a single turtle file to neo4j 
    def import_turtle_file(self, path_ttl_file: str|Path, delete_label: str):
        self._delete_nodes_with_label(delete_label)
        with open(path_ttl_file, "r") as file:
            print(f"Importing file {path_ttl_file}...")
            graph = self._neo4j_db
            graph.parse(file, format="ttl")
            graph.commit()
            
    

    @property
    def _neo4j_db(self) -> Graph:
        """Get the Neo4j Graph database connection."""
        with self.driver.session() as session:
            cypher = (
                "CREATE CONSTRAINT n10s_unique_uri IF NOT EXISTS "
                "FOR (r:Resource) REQUIRE r.uri IS UNIQUE"
            )
            session.run(cypher)

        auth_data = {
            "uri": self.neo4j_uri,
            "database": "neo4j",
            "user": self.neo4j_user,
            "pwd": self.neo4j_pwd,
        }

        config = Neo4jStoreConfig(
            auth_data=auth_data,
            custom_prefixes={},
            handle_vocab_uri_strategy=HANDLE_VOCAB_URI_STRATEGY.IGNORE,
            batching=True,
        )

        neo4j_db = Graph(store=Neo4jStore(config=config))
        return neo4j_db

    def _delete_nodes_with_label(self, node_label: str | None = None):
        if node_label is None:
            node_label = "Resource"
        with self.driver.session() as session:
            cypher: str = f"""MATCH (n:{node_label})
                CALL (n) {{
                WITH n
                DETACH DELETE n
                }} IN TRANSACTIONS OF 1000 ROWS;"""
            cypher = cast(LiteralString, cypher)
            session.run(cypher)
            
            
            
            
