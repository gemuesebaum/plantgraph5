import os 
import logging

import uvicorn

from fastapi import Body, Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from sqlalchemy import Engine, create_engine, func, or_, select
from sqlalchemy.orm import Session, aliased

from plantgraph5.api import schemas 
from plantgraph5.constants import (
    MYSQL_CONN_STR
)
# Will work as soon as Ari is finished
# from plantgraph5.manager import manager, models
# from plantgraph5.ethnobot_v1 import turtle as ethnobot_v1_turtle
from plantgraph5.go_terms import turtle as go_terms_turtle

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

USERNAME = os.environ.get("IPNI_API_USERNAME", "admin")
PASSWORD = os.environ.get("IPNI_API_PASSWORD", "admin")

def get_engine() -> Engine:
    conn_url = os.environ.get("CONNECTION_STR", MYSQL_CONN_STR)
    engine: Engine = create_engine(conn_url)
    return engine

app = FastAPI(
    title="PlantGraph API",
    description= "API for querying the additional databases in PlantGraph, namely GO Terms and Ethnobotanical data",
    version="0.1.0"
)

def get_session():
    engine: Engine = get_engine()
    session = Session(bind=engine)
    try:
        yield session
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

@app.get(path="/import_data", tags=["Manage API & Database"])
async def import_data(
    force_download: bool = Query(
        False,
        description=(
            "Whether to re-download data files even if they already exist,"
            " ensuring the newest version."
        ),
    ),
    delete_files: bool = Query(
        False,
        description=(
            "Whether to delete the downloaded files"
            " after importing them into the database."
        ),
    ),
) -> dict[str, int]:
    """Download data (if it doesnt exist yes or if force_download is set to True) and load it into the database.
    """
    try:
        dbm = manager.DbManager()
        result = dbm.import_data(
            force_download=force_download, delete_files=delete_files
        )
    except Exception as e:
        logger.error(f"Error importing data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error importing data. {e}",
        ) from e
    return result