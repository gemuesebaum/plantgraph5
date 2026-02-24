import os 
import logging
from typing import Any, Generator
import zipfile

import uvicorn
import secrets

from fastapi import Body, Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from sqlalchemy import Engine, create_engine, func, or_, select
from sqlalchemy.orm import Session, aliased

from plantgraph5.api import schemas 
from plantgraph5.constants import (
    ETHNOBOT_URL,
    MYSQL_CONN_DB,
    PATH_ETHNOBOT_DB,
    PATH_ETHNOBOT_ZIP,
    PATH_DATA_FOLDER,
    SQLITE_BIOKB_CONN_STR,
    SQLITE_ETHNOBOT_V1_CONN_STR,
    SQLITE_ETHNOBOT_CONN_STR,
    ETHNOBOT_V1_URL,
    PATH_ETHNOBOT_V1_DB
)
from plantgraph5.manager.importer import DBImporter
# from plantgraph5.ethnobot_v1 import turtle as ethnobot_v1_turtle
from plantgraph5.go_terms import turtle as go_terms_turtle

from biokb_chebi.db import models as biokb_chebi_models
from biokb_ipni.db import models as biokb_ipni_models
from biokb_coconut.db import models as biokb_coconut_models
from biokb_taxtree.db import models as biokb_taxtree_models
from biokb_wcvp.db import models as biokb_wcvp_models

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
    elif database == "ethnobotv1":
        conn_str = os.environ.get("CONNECTION_STR", SQLITE_ETHNOBOT_V1_CONN_STR)
    elif database == "ethnobot":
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

# @app.get(path="/import_data", tags=["Manage API & Database"])
# async def import_data(
#     force_download: bool = Query(
#         False,
#         description=(
#             "Whether to re-download data files even if they already exist,"
#             " ensuring the newest version."
#         ),
#     ),
#     delete_files: bool = Query(
#         False,
#         description=(
#             "Whether to delete the downloaded files"
#             " after importing them into the database."
#         ),
#     ),
# ) -> dict[str, int]:
#     """Download data (if it doesnt exist yes or if force_download is set to True) and load it into the database.
#     """
#     try:
#         dbm = manager.DbManager()
#         result = dbm.import_data(
#             force_download=force_download, delete_files=delete_files
#         )
#     except Exception as e:
#         logger.error(f"Error importing data: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail=f"Error importing data. {e}",
#         ) from e
#     return result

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
                zip_ref.extractall(PATH_DATA_FOLDER)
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