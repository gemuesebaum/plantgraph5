"""
The core of the class setups was created by our good colleague Christian Ebeling.
We simply adapted the classes to our specific needs.

The classes can be used to download and import already existing turtle files 
to a Neo4j knowledge graph.
"""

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
        download_path: str = self.download_path

        if not os.path.exists(download_path):
            print(f"Downloading dataset '{self.basic_label}' from {self.download_url} ...")
            urlretrieve(self.download_url, download_path)
            print(f"Successfully downloaded zip file at '{download_path}'")
        else:
            print(f"Dataset '{self.basic_label}' already exists at '{download_path}'")
            
            
            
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
        
        self.datasets: dict[str, Dataset] = {
            c.LABEL_WCVP: Dataset(url_id=c.URL_ID_WCVP, basic_label=c.LABEL_WCVP),
            c.LABEL_TAXTREE: Dataset(url_id=c.URL_ID_TAXTREE, basic_label=c.LABEL_TAXTREE),
            c.LABEL_COCONUT: Dataset(url_id=c.URL_ID_COCONUT, basic_label=c.LABEL_COCONUT),
            c.LABEL_CMAUP: Dataset(url_id=c.URL_ID_CMAUP, basic_label=c.LABEL_CMAUP),
            c.LABEL_BRENDA: Dataset(url_id=c.URL_ID_BRENDA, basic_label=c.LABEL_BRENDA),
            c.LABEL_CHEBI: Dataset(url_id=c.URL_ID_CHEBI, basic_label=c.LABEL_CHEBI),
        }
                        
    
    # Function to import ttl files from a zip file to neo4j 
    def import_turtle_zip(self, path_zip_file: str, delete_label: str):
        """Import turtle files from a zip file into Neo4J.
        Args:
            path_ttl_file (str): Path to the zip file containing turtle files.
        """
        self._delete_nodes_with_label(delete_label)
        with zipfile.ZipFile(path_zip_file, "r") as z:
            turtle_file_names = [x for x in z.namelist() if x.endswith(".ttl")]
            with tqdm(turtle_file_names) as pbar:
                for turtle_file_name in pbar:
                    pbar.set_description(f"Processing {turtle_file_name}")
                    with z.open(turtle_file_name) as file_io:
                        self._neo4j_db.parse(file_io, format="ttl")
                        
                        
    # Function to import a single turtle file to neo4j 
    def import_turtle_file(self, path_ttl_file: str | Path, delete_label: str):
        """Import a turtle file into Neo4J. 
        The function deletes all nodes with the specified label before importing the new data.
        Also it closes the Neo4j connection after the import is finished.

        Args:
            path_ttl_file (str | Path): Path to the turtle file to be imported.
            delete_label (str): Label of the nodes to be deleted before importing the new data.
        """
        self._delete_nodes_with_label(delete_label)
        
        print(f"Importing file {path_ttl_file}...")
        
        graph = self._neo4j_db
        try:
            graph.parse(str(path_ttl_file), format="ttl")
            graph.commit()
            print(f"Finished importing.")
        finally:
            graph.close()
            
    
    def import_dataset(self, label: str) -> None:
        """Download and import dataset to Neo4j.
        Args:
            label (str | Path): Dataset/Node label that should be imported.
        """
        if label not in self.datasets:
            raise ValueError(f"Dataset with label '{label}' does not exist in self.datasets.")

        ds = self.datasets[label]
      
        try:
            ds.download()
            zip_path: str = ds.download_path  
        except Exception as e:
            print(
                f"Failed to download dataset '{label}' from {ds.download_url}\n"
                f"Due to the following error: {e}\nSkipping import!"
            )
            return  

        try:
            print(f"Importing Dataset: {label}")
            self.import_turtle_zip(zip_path, delete_label=label)
            print(f"Successfully imported dataset '{label}'.")
        except Exception as e:
            print(
                f"Failed to import dataset '{label}' into Neo4j.\n"
                f"Due to the following error: {e}\nSkipping import!"
            )
           
    def import_wcvp(self) -> None:
        """Downloads and imports WCVP data to Neo4j"""
        self.import_dataset(c.LABEL_WCVP)
  
    def import_taxtree(self) -> None:
        """Downloads and imports TaxTree data to Neo4j"""
        self.import_dataset(c.LABEL_TAXTREE)

    def import_coconut(self) -> None:
        """Downloads and imports Coconut data to Neo4j"""
        self.import_dataset(c.LABEL_COCONUT)

    def import_cmaup(self) -> None:
        """Downloads and imports cmaup data to Neo4j"""
        self.import_dataset(c.LABEL_CMAUP)

    def import_brenda(self) -> None:
        """Downloads and imports Brenda data to Neo4j"""
        self.import_dataset(c.LABEL_BRENDA)

    def import_chebi(self) -> None:
        """Downloads and imports ChEBI data to Neo4j"""
        self.import_dataset(c.LABEL_CHEBI)
    
    def import_all_biokb(self) -> None: 
        """Downloads and imports WCVP, TaxTree,
        Coconut, cmaup, Brenda, ChEBI data to Neo4j
        """
        for k in self.datasets.keys():
            self.import_dataset(k)
         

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

    def _delete_nodes_with_label(self, node_label: str | None = None) -> None:
        """Deletes nodes in the Neo4j knowledge graph with the label passed to the
        function
        
        Args:
            node_label (str | Path): Node label that should be removed.
        
        """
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
            
            
            
            
