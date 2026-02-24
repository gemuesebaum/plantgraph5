import os 
import logging
from typing import Any, Generator, Tuple, Tuple
import zipfile

import uvicorn
import secrets

from fastapi import Body, Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from sqlalchemy import Engine, Select, Select, create_engine, func, or_, select
from sqlalchemy.orm import Session, aliased

from plantgraph5.api import schemas 
from plantgraph5.constants import (
    ETHNOBOT_URL,
    MYSQL_CONN_DB,
    PATH_ETHNOBOT_DB,
    PATH_ETHNOBOT_ZIP,
    PATH_DATA_FOLDER,
    PATH_DB_FOLDER,
    SQLITE_BIOKB_CONN_STR,
    SQLITE_ETHNOBOT_V1_CONN_STR,
    SQLITE_ETHNOBOT_CONN_STR,
    ETHNOBOT_V1_URL,
    PATH_ETHNOBOT_V1_DB
)
from plantgraph5.db.importer import DBImporter
# from plantgraph5.ethnobot_v1 import turtle as ethnobot_v1_turtle
from plantgraph5.go_terms import turtle as go_terms_turtle

from biokb_chebi.db import models as biokb_chebi_models
from biokb_ipni.db import models as biokb_ipni_models
from biokb_coconut.db import models as biokb_coconut_models
from biokb_taxtree.db import models as biokb_taxtree_models
from biokb_wcvp.db import models as biokb_wcvp_models

from plantgraph5.ethnobot_v1 import models as ethnobot_v1_models
from plantgraph5.ethnobot_v2 import models as ethnobot_v2_models

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

USERNAME = os.environ.get("IPNI_API_USERNAME", "admin")
PASSWORD = os.environ.get("IPNI_API_PASSWORD", "admin")

def verify_credentials(credentials: HTTPBasicCredentials = Depends(HTTPBasic())):
    is_correct_username = secrets.compare_digest(credentials.username, USERNAME)
    is_correct_password = secrets.compare_digest(credentials.password, PASSWORD)
    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )

app = FastAPI(
    title="PlantGraph API",
    summary="API for querying the additional databases in PlantGraph, namely GO Terms and Ethnobotanical data.",
    description= """Note that the default connection string is set to a local SQLite Database - for the biokb libraries, this is located in the user's home directory under .biokb/biokb.db, 
    the Ethnobot database will be located in this library's data/ folder located in the root of the library's directory. 
    To use a different database, set the CONNECTION_STR environment variable to a valid SQLAlchemy connection string, e.g. for MySQL: mysql+pymysql://user:password@host:port/database.
    It is also possible to manually export a valid Connection String in a Python terminal, e.g. by running the following code:
    export CONNECTION_STR="mysql+pymysql://user:password@host:port/database""",
    version="0.1.0"
)

# Get Engine will take one of either biokb, ethnobotv1 or ethnobotv2 as an argument, and return an engine connected to the corresponding database.
def get_engine(database) -> Engine:
    if database == "biokb":
        conn_str = os.environ.get("CONNECTION_STR", SQLITE_BIOKB_CONN_STR)
    elif database == "ethnobot_v1":
        conn_str = os.environ.get("CONNECTION_STR", SQLITE_ETHNOBOT_V1_CONN_STR)
    elif database == "ethnobot_v2":
        conn_str = os.environ.get("CONNECTION_STR", SQLITE_ETHNOBOT_CONN_STR)
    else:
        conn_str = MYSQL_CONN_DB
    engine: Engine = create_engine(conn_str)
    return engine

# Get Session will take one of either biokb, ethnobotv1 or ethnobotv2 as an argument, and return a session connected to the corresponding database.
def get_session(database):
    engine: Engine = get_engine(database)
    session = Session(bind=engine)
    try:
        return session
    finally:
        session.close()



def run_api(host: str = "127.0.0.1", port: int = 8000) -> None:
    uvicorn.run(
        app="plantgraph5.api.main:app",
        host=host,
        port=port,
        log_level="warning",
    )


### API Endpoints ### 

@app.get(path="/", tags=["Manage API & Database"])
async def check_API_health():
    return {"message": "API is healthy, up and running!"}

@app.get(path="/biokb/check_databases", tags=["Manage API & Database"])
async def check_biokb_databases():
    """Endpoint to check if the connection to the biokb database is working by running a simple query on each of the tables in the biokb database.
    """
    try:
        session = get_session("biokb")
        chebi_count = session.execute(select(func.count()).select_from(biokb_chebi_models.Compound)).scalar() or 0
        ipni_count = session.execute(select(func.count()).select_from(biokb_ipni_models.Name)).scalar() or 0
        coconut_count = session.execute(select(func.count()).select_from(biokb_coconut_models.Compound)).scalar() or 0
        taxtree_count = session.execute(select(func.count()).select_from(biokb_taxtree_models.Name)).scalar() or 0
        wcvp_count = session.execute(select(func.count()).select_from(biokb_wcvp_models.Plant)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to biokb database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to biokb database. {e}",
        ) from e
    return {
        "Chebi Compound Count": chebi_count,
        "IPNI Plant Count": ipni_count,
        "Coconut Compound Count": coconut_count,
        "Taxtree Taxon Count": taxtree_count,
        "WCVP Plant Count": wcvp_count
    }

@app.get(path="/ethnobot_v1/check_database", tags=["Manage API & Database"])
async def check_ethnobot_v1_database():
    """Endpoint to check if the connection to the ethnobot v1 database is working. Should normally return 11507 species"""
    try:
        session = get_session("ethnobot_v1")
        count = session.execute(select(func.count()).select_from(ethnobot_v1_models.Species)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to ethnobot v1 database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to ethnobot v1 database. {e}",
        ) from e
    return {"Ethnobot V1 Plant Species Count": count}

@app.get(path="/ethnobot_v2/check_database", tags=["Manage API & Database"])
async def check_ethnobot_v2_database():
    """Endpoint to check if the connection to the ethnobot v2 database is working. Should normally return 6695 articles."""
    try:
        session = get_session("ethnobot_v2")
        count = session.execute(select(func.count()).select_from(ethnobot_v2_models.Article)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to ethnobot v2 database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to ethnobot v2 database. {e}",
        ) from e
    return {"Ethnobot V2 Article Count": count}

@app.get(path="/biokb_chebi/", tags=["BioKB_ChEBI"])
async def check_biokb_chebi_connection(
    session: Session = Depends(lambda: get_session("biokb"))
) -> dict[str, int]:
    """Endpoint to check if the connection to the biokb database is working by running a simple query on the chebi compounds table.
    """
    try:
        result = session.execute(select(func.count()).select_from(biokb_chebi_models.Compound)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to biokb database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to biokb database. {e}",
        ) from e
    return {"Chebi Compound Count": result}

@app.get(path="/biokb_chebi_compounds/", tags=["BioKB_ChEBI"])
async def query_chebi_compounds(
    limit = Query(10, description="The maximum number of compounds to return."),
    offset = Query(0, description="The number of compounds to skip before starting to return results."),
    session: Session = Depends(lambda: get_session("biokb")),
):
    return session.execute(select(biokb_chebi_models.Compound).limit(limit).offset(offset)).scalars().all()

@app.get(path="/ethnobot_v1/download", tags=["Ethnobot V1"])
async def download_ethnobot_v1_data(
    force_download: bool = Query(default=False, description="Whether to re-download the data file even if it already exists, ensuring the newest version."),

):
    """Endpoint to download the ethnobotanical data from the Ethnobot V1 database into the data folder, and extract the database into the db folder. 
    
    The database is available as a database file directly, so we don't need to import anything"""
    dbi = DBImporter()
    try:
        if not force_download and os.path.exists(PATH_ETHNOBOT_V1_DB):
            return {"message": "Ethnobot V1 database file already exists. Set force=True to re-download and overwrite."}
        dbi._download(ETHNOBOT_V1_URL, PATH_ETHNOBOT_V1_DB, force=force_download)
        return {"message": "Ethnobot V1 data in SQLITE database format downloaded successfully!"}
    except Exception as e:
        logger.error(f"Error downloading and loading Ethnobot V1 data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error downloading and loading Ethnobot V1 data. {e}",
        ) from e

@app.get(path="/ethnobot_v2/download", tags=["Ethnobot V2"])
async def download_ethnobot_v2_data(
    force_download: bool = Query(default=False, description="Whether to re-download the data file even if it already exists, ensuring the newest version."),
    delete_zip: bool = Query(default=True, description="Whether to delete the downloaded zip file after extracting the database file from it.")
):
    """Endpoint to download the ethnobotanical data from the Ethnobot V2 database into the data folder, and extract the database into the db folder
    
    The database is available as a zip file, so we need to download the zip file, extract the database file from it, and then optionally delete the zip file after extraction (default to True) to save space.
    
    Note that the database file represents the second version of the ethnobot database, but is called prog_lab2.db"""
    dbi = DBImporter()
    try:
        if not force_download and os.path.exists(PATH_ETHNOBOT_DB):
            return {"message": "Ethnobot V2 database file already exists. Set force=True to re-download and overwrite."}
        else:
            # Download the zip file
            print("Downloading Ethnobot V2 data...")
            dbi._download(ETHNOBOT_URL, PATH_ETHNOBOT_ZIP, force=force_download)
            # Extract the zip file into the same directory
            with zipfile.ZipFile(PATH_ETHNOBOT_ZIP, 'r') as zip_ref:
                zip_ref.extractall(PATH_DB_FOLDER)
            # Afterwards, delete the zip file if it was given to the API query (default to True)
            if delete_zip:
                os.remove(PATH_ETHNOBOT_ZIP)
            return {"message": "Ethnobot V2 data in SQLITE database format downloaded successfully!"}
    except Exception as e:
        logger.error(f"Error downloading and loading Ethnobot V2 data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error downloading and loading Ethnobot V2 data. {e}",
        ) from e
    
@app.get(path="/ethnobot_v2/articles/", tags=["Ethnobot V2"])
async def search_ethnobot_v2_articles(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    pmcid: int | None = Query(default=None, description="The PubMed Central ID (PMCID) of the article to search for."),
    pmid: int | None = Query(default=None, description="The PubMed ID (PMID) of the article to search for."),
    doi: str | None = Query(default=None, description="The DOI of the article to search for."),
    journal_id: int | None = Query(default=None, description="The journal ID of the article to search for."),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

):
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters = {
        "pmcid": pmcid,
        "pmid": pmid,
        "doi": doi,
        "journal_id": journal_id
    }
    # First, we basically set the statement to select everything
    stmt = select(ethnobot_v2_models.Article)
    # And then we filter the select statement using the given filters (if they are given, of course)
    for key, value in filters.items():
        if value is not None:
            stmt: Select[Tuple[ethnobot_v2_models.Article]] = stmt.where(getattr(ethnobot_v2_models.Article, key) == value)
    return session.execute(stmt.limit(limit).offset(offset)).scalars().all()

@app.get(path="/ethnobot_v2/journals/", tags=["Ethnobot V2"])
async def search_ethnobot_v2_journals(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    id: int | None = Query(default=None, description="The ID of the journal to search for."),
    nlm_ta: str | None = Query(default=None, description="The NLM Title Abbreviation of the journal to search for. (see https://www.ncbi.nlm.nih.gov/nlmcatalog/journals for more information)"),
    limit: int = Query(default=10, description="The maximum number of journals to return."),
    offset: int = Query(default=0, description="The number of journals to skip before starting to return results."),

):
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters = {
        "id": id,
        "nlm_ta": nlm_ta
    }
    # First, we basically set the statement to select everything
    stmt = select(ethnobot_v2_models.Journal)
    # And then we filter the select statement using the given filters (if they are given, of course)
    for key, value in filters.items():
        if value is not None:
            stmt: Select[Tuple[ethnobot_v2_models.Journal]] = stmt.where(getattr(ethnobot_v2_models.Journal, key) == value)
    return session.execute(stmt.limit(limit).offset(offset)).scalars().all()

@app.get(path="/ethnobot_v2/tables/", tags=["Ethnobot V2"])
async def search_ethnobot_v2_tables(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    table_id: int | None = Query(default=None, description="The ID of the table to search for."),
    pmcid: int | None = Query(default=None, description="The PubMed Central ID (PMCID) of the article to search for."),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

):
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters = {
        "id": table_id,
        "article_id": pmcid
    }
    # First, we basically set the statement to select everything
    stmt = select(ethnobot_v2_models.TableInArticle)
    # And then we filter the select statement using the given filters (if they are given, of course)
    for key, value in filters.items():
        if value is not None:
            stmt: Select[Tuple[ethnobot_v2_models.TableInArticle]] = stmt.where(getattr(ethnobot_v2_models.TableInArticle, key) == value)
    return session.execute(stmt.limit(limit).offset(offset)).scalars().all()

@app.get(path="/ethnobot_v2/plants/", tags=["Ethnobot V2"])
async def search_ethnobot_v2_plants(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    plant_name: str | None = Query(default=None, description="The name of the plant to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    ipni_id: str | None = Query(default=None, description="The IPNI ID of the plant to search for. Note that this searched for IPNI IDs that are contained in the database, so it can also return results for non-exact matches, e.g. if the given IPNI ID is a substring of the IPNI ID in the database. (example: searching for '92939-1' will also return '292939-1')"),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

):
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters = {
        "plant_names": plant_name,
        "ipni_ids": ipni_id
    }
    # First, we basically set the statement to select everything
    stmt = select(ethnobot_v2_models.TableDiseaseTaxon)
    # And then we filter the select statement using the given filters (if they are given, of course)
    for key, value in filters.items():
        if value is not None:
            if key == "plant_names":
                stmt: Select[Tuple[ethnobot_v2_models.TableDiseaseTaxon]] = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.taxon.contains(value))
            elif key == "ipni_ids":
                stmt: Select[Tuple[ethnobot_v2_models.TableDiseaseTaxon]] = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.ipni.contains(value))

    return session.execute(stmt.limit(limit=limit).offset(offset)).scalars().all()

@app.get(path="/ethnobot_v2/plants/with_tables_and_diseases/", tags=["Ethnobot V2"])
async def search_ethnobot_v2_plants_with_tables_and_diseases(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    plant_name: str | None = Query(default=None, description="The name of the plant to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    ipni_id: str | None = Query(default=None, description="The IPNI ID of the plant to search for. Note that this searched for IPNI IDs that are contained in the database, so it can also return results for non-exact matches, e.g. if the given IPNI ID is a substring of the IPNI ID in the database. (example: searching for '92939-1' will also return '292939-1')"),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

):
    
    # Start with a select on TableInArticle, joined with TableDiseaseTaxon to query on actual columns
    stmt = select(ethnobot_v2_models.TableInArticle).join(ethnobot_v2_models.TableDiseaseTaxon)
    
    # Filter by plant name or IPNI ID if provided
    if plant_name is not None:
        stmt = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.taxon.contains(plant_name))
    if ipni_id is not None:
        stmt = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.ipni.contains(ipni_id))
    
    # # Select only Article ID and table ID columns to avoid overly long html outputs (important to use maintain_column_froms to not remove the column names)
    filtered_stmt: Select[Tuple[int, str, str, str, int]] = stmt.with_only_columns(ethnobot_v2_models.TableDiseaseTaxon.table_id, 
                                                                    ethnobot_v2_models.TableDiseaseTaxon.taxon,
                                                                    ethnobot_v2_models.TableDiseaseTaxon.ipni,
                                                                    ethnobot_v2_models.TableDiseaseTaxon.disease,
                                                                    ethnobot_v2_models.TableInArticle.article_id,
                                                                    maintain_column_froms=True)

    # # Use distinct to avoid duplicate TableInArticle rows when multiple diseases match
    filtered_stmt = filtered_stmt.distinct()
    
    # We also need to use .mappings() instead of .scalars() here, since the result is not dict-like anymore
    return session.execute(filtered_stmt.limit(limit).offset(offset)).mappings().all()

@app.get(path="/ethnobot_v2/diseases/", tags=["Ethnobot V2"])
async def search_ethnobot_v2_diseases(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    disease_name: str | None = Query(default=None, description="The name of the disease to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),
):

    stmt = select(ethnobot_v2_models.TableDiseaseTaxon)

    if disease_name is not None:
        stmt = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.disease.contains(disease_name))

    return session.execute(stmt.limit(limit=limit).offset(offset)).scalars().all()

@app.get(path="/ethnobot_v2/diseases/with_plants_and_articles/", tags=["Ethnobot V2"])
async def search_ethnobot_v2_diseases_with_plants_and_articles(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    disease_name: str | None = Query(default=None, description="The name of the disease to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

):
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters = {
        "disease": disease_name
    }
    # First, we basically set the statement to select everything and join it with Table in Article to also get the associated article ID
    stmt = select(
        ethnobot_v2_models.TableDiseaseTaxon, 
        ethnobot_v2_models.TableInArticle.id.label("table_id"), 
        ethnobot_v2_models.Article.pmcid, 
        ethnobot_v2_models.Article.doi).select_from(ethnobot_v2_models.TableDiseaseTaxon).join(ethnobot_v2_models.TableInArticle).join(ethnobot_v2_models.Article)

    if disease_name is not None:
        stmt = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.disease.contains(disease_name))

    return session.execute(stmt.limit(limit=limit).offset(offset)).mappings().all()