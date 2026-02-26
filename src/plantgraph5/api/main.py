import os 
import logging
from typing import Any, Tuple
import zipfile

# Row Mapping and Sequence for the return values of SQLAlchemy queries (actually seem to return lists, but complain about this type annotation)
from sqlalchemy.engine.row import RowMapping
from collections.abc import Sequence 

import uvicorn
import secrets

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from sqlalchemy import Engine, Select, create_engine, func, select
from sqlalchemy.orm import Session

from plantgraph5.constants import (
    ETHNOBOT_URL,
    MYSQL_CONN_DB,
    PATH_ETHNOBOT_DB,
    PATH_ETHNOBOT_ZIP,
    PATH_DB_FOLDER,
    SQLITE_BIOKB_CONN_STR,
    SQLITE_ETHNOBOT_V1_CONN_STR,
    SQLITE_ETHNOBOT_CONN_STR,
    ETHNOBOT_V1_URL,
    PATH_ETHNOBOT_V1_DB
)
from plantgraph5.db.importer import DBImporter
from plantgraph5.go_terms import turtle as go_terms_turtle

from biokb_chebi import import_data as biokb_chebi_import_data
from biokb_chebi.db import models as biokb_chebi_models
from biokb_ipni import import_data as biokb_ipni_import_data
from biokb_ipni.db import models as biokb_ipni_models
from biokb_coconut import import_data as biokb_coconut_import_data
from biokb_coconut.db import models as biokb_coconut_models
from biokb_taxtree import import_data as biokb_taxtree_import_data
from biokb_taxtree.db import models as biokb_taxtree_models
from biokb_wcvp import import_data as biokb_wcvp_import_data
from biokb_wcvp.db import models as biokb_wcvp_models

from plantgraph5.ethnobot_v1 import models as ethnobot_v1_models
from plantgraph5.ethnobot_v1.models import Base as ethnobot_v1_Base
from plantgraph5.ethnobot_v2 import models as ethnobot_v2_models
from plantgraph5.ethnobot_v2.models import Base as ethnobot_v2_Base

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

USERNAME = os.environ.get("API_USERNAME", "admin")
PASSWORD = os.environ.get("API_PASSWORD", "admin")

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
    the Ethnobot databases will be located in this library's dbs/ folder located in the root of the library's directory. 
    To use a different database/directory, set the CONNECTION_STR environment variable to a valid SQLAlchemy connection string, e.g. for MySQL: mysql+pymysql://user:password@host:port/database.
    It is also possible to manually export a valid Connection String in a Python terminal, e.g. by running the following code:
    export CONNECTION_STR="mysql+pymysql://user:password@host:port/database""",
    version="0.1.0"
)

# Get Engine will take one of either biokb, ethnobotv1 or ethnobotv2 as an argument, and return an engine connected to the corresponding database.
def get_engine(database) -> Engine:
    if database == "biokb":
        conn_str: str = os.environ.get("CONNECTION_STR", SQLITE_BIOKB_CONN_STR)
    elif database == "ethnobot_v1":
        conn_str: str = os.environ.get("CONNECTION_STR", SQLITE_ETHNOBOT_V1_CONN_STR)
    elif database == "ethnobot_v2":
        conn_str: str = os.environ.get("CONNECTION_STR", SQLITE_ETHNOBOT_CONN_STR)
    else:
        conn_str: str = os.environ.get("CONNECTION_STR", MYSQL_CONN_DB)
    engine: Engine = create_engine(url=conn_str)
    return engine

# Get Session will take one of either biokb, ethnobotv1 or ethnobotv2 as an argument, and return a session connected to the corresponding database.
def get_session(database) -> Session:
    engine: Engine = get_engine(database=database)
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

##############################
###                        ###
### Manage API & Databases ### 
###                        ###
##############################

@app.get(path="/", tags=["Manage API & Databases"])
async def check_API_health() -> dict[str, str]:
    return {"message": "API is healthy, up and running!"}

@app.get(path="/biokb/check_databases", tags=["Manage API & Databases"])
async def check_biokb_databases() -> dict[str, int]:
    """Endpoint to check if the connection to the biokb database is working by running a simple query on each of the tables in the biokb database.
    """
    try:
        session: Session = get_session("biokb")
        chebi_count: int = session.execute(select(func.count()).select_from(biokb_chebi_models.Compound)).scalar() or 0
        ipni_count: int = session.execute(select(func.count()).select_from(biokb_ipni_models.Name)).scalar() or 0
        coconut_count: int = session.execute(select(func.count()).select_from(biokb_coconut_models.Compound)).scalar() or 0
        taxtree_count: int = session.execute(select(func.count()).select_from(biokb_taxtree_models.Name)).scalar() or 0
        wcvp_count: int = session.execute(select(func.count()).select_from(biokb_wcvp_models.Plant)).scalar() or 0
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

@app.get(path="/ethnobot_v1/check_database", tags=["Manage API & Databases"])
async def check_ethnobot_v1_database() -> dict[str, int]:
    """Endpoint to check if the connection to the ethnobot v1 database is working. Should normally return 11507 species"""
    try:
        session: Session = get_session(database="ethnobot_v1")
        count: int = session.execute(select(func.count()).select_from(ethnobot_v1_models.Species)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to ethnobot v1 database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to ethnobot v1 database. {e}",
        ) from e
    return {"Ethnobot V1 Plant Species Count": count}

@app.get(path="/ethnobot_v2/check_database", tags=["Manage API & Databases"])
async def check_ethnobot_v2_database() -> dict[str, int]:
    """Endpoint to check if the connection to the ethnobot v2 database is working. Should normally return 6695 articles."""
    try:
        session: Session = get_session(database="ethnobot_v2")
        count: int = session.execute(select(func.count()).select_from(ethnobot_v2_models.Article)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to ethnobot v2 database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to ethnobot v2 database. {e}",
        ) from e
    return {"Ethnobot V2 Article Count": count}

#####################
###               ###
### Biokb ChEBI   ### 
###               ###
#####################

@app.get(path="/biokb_chebi/", tags=["BioKB_ChEBI"])
async def check_biokb_chebi_connection(
    session: Session = Depends(dependency=lambda: get_session(database="biokb"))
) -> dict[str, int]:
    """Endpoint to check if the connection to the biokb database is working by running a simple query on the chebi compounds table.
    """
    try:
        result: int = session.execute(select(func.count()).select_from(biokb_chebi_models.Compound)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to biokb database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to biokb database. {e}",
        ) from e
    return {"Chebi Compound Count": result}

@app.get(path="/biokb_chebi/import/", tags=["BioKB_ChEBI"])
async def import_biokb_chebi_data(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    force_download: bool = Query(default=False, description="Whether to force the re-download of the data even if it already exists."),
    delete_files: bool = Query(default=False, description="Whether to delete the downloaded files after importing."),
) -> dict[str, str]:
    """Endpoint to import data into the biokb chebi database. WARNING: May take an hour to run. 
    Note: If there is no custom API Password and username defined in the .env file, the username and password will both be 'admin'"""
    try:
        biokb_chebi_import_data(engine=get_engine("biokb"), force_download=force_download, delete_files=delete_files)
    except Exception as e:
        logger.error(f"Error importing biokb chebi data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error importing biokb chebi data. {e}",
        ) from e
    return {"message": "Successfully imported biokb chebi data."}

@app.get(path="/biokb_chebi/compounds/", tags=["BioKB_ChEBI"], response_model=None)
async def query_chebi_compounds(
    compound_id: int | None = Query(default=None, description="The ChEBI ID of the compound to search for."),
    name: str | None = Query(default=None, description="The name of the compound to search for."),
    inchi_key: str | None = Query(default=None, description="The InChIKey of the compound to search for."),
    formula: str | None = Query(default=None, description="The chemical formula of the compound to search for."),
    limit = Query(default=10, description="The maximum number of compounds to return."),
    offset = Query(default=0, description="The number of compounds to skip before starting to return results."),
    session: Session = Depends(lambda: get_session("biokb")),
) -> Sequence[RowMapping]:
    
    # First, we basically set the statement to select relevant tables from all joined relevant tables
    stmt: Select[Tuple[str | None, str, int, str | None, str | None]] = select(
        biokb_chebi_models.Compound.definition,
        biokb_chebi_models.Compound.name,
        biokb_chebi_models.Compound.id,
        biokb_chebi_models.Structure.standard_inchi_key,
        biokb_chebi_models.ChemicalData.formula
        ).select_from(
            biokb_chebi_models.Compound).join(
                biokb_chebi_models.Name).join(
                    biokb_chebi_models.Structure).join(
                        biokb_chebi_models.ChemicalData
                    )

    # Then we filter the select statement using the given filters (if they are given, of course)
    if compound_id is not None:
        stmt = stmt.where(biokb_chebi_models.Compound.id == compound_id)
    if name is not None:
        stmt = stmt.where(biokb_chebi_models.Name.name.contains(name))
    if inchi_key is not None:
        stmt = stmt.where(biokb_chebi_models.Structure.standard_inchi_key == inchi_key)
    if formula is not None:
        stmt = stmt.where(biokb_chebi_models.ChemicalData.formula == formula)

    # Only select distinct compounds, since the joins can create duplicates if a compound has multiple names or structures. We can still return the full compound objects with all their relationships, we just need to add distinct to the query.
    stmt = stmt.distinct()

    return session.execute(stmt.limit(limit).offset(offset)).mappings().all()


#####################
###               ###
### Biokb IPNI    ### 
###               ###
#####################


@app.get(path="/biokb_ipni/", tags=["BioKB_IPNI"])
async def check_biokb_ipni_connection(
    session: Session = Depends(lambda: get_session("biokb"))
) -> dict[str, int]:
    """Endpoint to check if the connection to the biokb database is working by running a simple query on the ipni plants table.
    """
    try:
        result: int = session.execute(select(func.count()).select_from(biokb_ipni_models.Name)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to biokb database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to biokb database. {e}",
        ) from e
    return {"IPNI Plant Count": result}

@app.get(path="/biokb_ipni/import/", tags=["BioKB_IPNI"])
async def import_biokb_ipni_data(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    force_download: bool = Query(default=False, description="Whether to force the re-download of the data even if it already exists."),
    delete_files: bool = Query(default=False, description="Whether to delete the downloaded files after importing."),
) -> dict[str, str]:
    """Endpoint to import data into the biokb ipni database.
    Note: If there is no custom API Password and username defined in the .env file, the username and password will both be 'admin'"""
    try:
        biokb_ipni_import_data(engine=get_engine("biokb"), force_download=force_download, delete_files=delete_files)
    except Exception as e:
        logger.error(f"Error importing biokb ipni data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error importing biokb ipni data. {e}",
        ) from e
    return {"message": "Successfully imported biokb ipni data."}

###
# Quick note about response_model=None:
# This is done because defining custom Pydantic Return models or schemas would be way out of scope for this project.
# FastAPI enforces Pydantic response model checking and for any endpoint that queries databases, the type annotation WILL include the SQLAlchemy model, which can not be serialized to a Pydantic response model.
# Thus, all database query endpoints will include response_model=None.
###
@app.get(path="/biokb_ipni/plants/", tags=["BioKB_IPNI"], response_model=None)
async def query_ipni_plants(
    ipni_id: str | None = Query(default=None, description="The IPNI ID of the plant to search for."),
    scientific_name: str | None = Query(default=None, description="The name of the plant to search for."),
    tax_id: int | None = Query(default=None, description="The (NCBI) taxonomic ID of the plant to search for."),
    rank: str | None = Query(default=None, description="The taxonomic rank of the plant to search for. Is mostly either gen., spec. or var."),
    limit = Query(10, description="The maximum number of plants to return."),
    offset = Query(0, description="The number of plants to skip before starting to return results."),
    session: Session = Depends(lambda: get_session("biokb")),
) -> Sequence[RowMapping]:
    
    # First, we basically set the statement to select relevant tables from all joined relevant tables
    stmt: Select[Tuple[biokb_ipni_models.Name]] = select(biokb_ipni_models.Name)

    # Then we filter the select statement using the given filters (if they are given, of course)
    if ipni_id is not None:
        stmt = stmt.where(biokb_ipni_models.Name.id == ipni_id)
    if scientific_name is not None:
        stmt = stmt.where(biokb_ipni_models.Name.scientific_name.contains(scientific_name))
    if tax_id is not None:
        stmt = stmt.where(biokb_ipni_models.Name.tax_id == tax_id)
    if rank is not None:
        stmt = stmt.where(biokb_ipni_models.Name.rank == rank)

    # Only select distinct compounds, since the joins can create duplicates if a compound has multiple names or structures. We can still return the full compound objects with all their relationships, we just need to add distinct to the query.
    stmt = stmt.distinct()

    return session.execute(stmt.limit(limit).offset(offset)).mappings().all()


#####################
###               ###
### Biokb Coconut ### 
###               ###
#####################


@app.get(path="/biokb_coconut/", tags=["BioKB_Coconut"])
async def check_biokb_coconut_connection(
    session: Session = Depends(lambda: get_session("biokb"))
) -> dict[str, int]:
    """Endpoint to check if the connection to the biokb database is working by running a simple query on the coconut compounds table.
    """
    try:
        result: int = session.execute(select(func.count()).select_from(biokb_coconut_models.Compound)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to biokb database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to biokb database. {e}",
        ) from e
    return {"Coconut Compound Count": result}

@app.get(path="/biokb_coconut/import/", tags=["BioKB_Coconut"])
async def import_biokb_coconut_data(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    force_download: bool = Query(default=False, description="Whether to force the re-download of the data even if it already exists."),
    delete_files: bool = Query(default=False, description="Whether to delete the downloaded files after importing."),
) -> dict[str, str]:
    """Endpoint to import data into the biokb coconut database.
    Note: If there is no custom API Password and username defined in the .env file, the username and password will both be 'admin'"""
    try:
        biokb_coconut_import_data(engine=get_engine("biokb"), force_download=force_download, delete_files=delete_files)
    except Exception as e:
        logger.error(f"Error importing biokb coconut data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error importing biokb coconut data. {e}",
        ) from e
    return {"message": "Successfully imported biokb coconut data."}


@app.get(path="/biokb_coconut/compounds/", tags=["BioKB_Coconut"], response_model=None)
async def query_coconut_compounds(
    coconut_identifier: str | None = Query(default=None, description="The Coconut Identifier of the compound to search for."),
    canonical_smiles: str | None = Query(default=None, description="The canonical SMILES of the compound to search for."),
    standard_inchi_key: str | None = Query(default=None, description="The standard InChIKey of the compound to search for."),
    name: str | None = Query(default=None, description="The name of the compound to search for."),
    formula: str | None = Query(default=None, description="The chemical formula of the compound to search for."),
    limit = Query(10, description="The maximum number of plants to return."),
    offset = Query(0, description="The number of plants to skip before starting to return results."),
    session: Session = Depends(lambda: get_session("biokb")),
) -> Sequence[biokb_coconut_models.Compound]:
    
    # Define the possible filters to search by
    filters: dict[str, str | None] = {
        "coconut_identifier": coconut_identifier,
        "canonical_smiles": canonical_smiles,
        "standard_inchi_key": standard_inchi_key,
        "name": name,
        "molecular_formula": formula
    }
    # First, we basically set the statement to select everything
    stmt = select(biokb_coconut_models.Compound)
    # And then we filter the select statement using the given filters (if they are given, of course)
    for key, value in filters.items():
        if value is not None:
            stmt: Select[Tuple[biokb_coconut_models.Compound]] = stmt.where(getattr(biokb_coconut_models.Compound, key) == value)
    return session.execute(stmt.limit(limit).offset(offset)).scalars().all()


#####################
###               ###
### Biokb TaxTree ### 
###               ###
#####################


@app.get(path="/biokb_taxtree/", tags=["BioKB_TaxTree"])
async def check_biokb_taxtree_connection(
    session: Session = Depends(lambda: get_session("biokb"))
) -> dict[str, int]:
    """Endpoint to check if the connection to the biokb database is working by running a simple query on the taxtree table.
    """
    try:
        result: int = session.execute(select(func.count()).select_from(biokb_taxtree_models.Name)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to biokb database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to biokb database. {e}",
        ) from e
    return {"TaxTree Species/Taxons Count": result}

@app.get(path="/biokb_taxtree/import/", tags=["BioKB_TaxTree"])
async def import_biokb_taxtree_data(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    force_download: bool = Query(default=False, description="Whether to force the re-download of the data even if it already exists."),
    delete_files: bool = Query(default=False, description="Whether to delete the downloaded files after importing."),
) -> dict[str, str]:
    """Endpoint to import data into the biokb taxtree database.
    Note: If there is no custom API Password and username defined in the .env file, the username and password will both be 'admin'"""
    try:
        biokb_taxtree_import_data(engine=get_engine("biokb"), force_download=force_download, delete_files=delete_files)
    except Exception as e:
        logger.error(f"Error importing biokb taxtree data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error importing biokb taxtree data. {e}",
        ) from e
    return {"message": "Successfully imported biokb taxtree data."}

@app.get(path="/biokb_taxtree/taxons/", tags=["BioKB_TaxTree"], response_model=None)
async def query_biokb_taxtree_taxons(
    tax_id: int | None = Query(default=None, description="The (NCBI) taxonomic ID of the taxon to search for."),
    name: str | None = Query(default=None, description="The scientific or common name of the taxon to search for. This will search for names that contain the given query string, so it can be used for partial matches."),
    limit = Query(10, description="The maximum number of plants to return."),
    offset = Query(0, description="The number of plants to skip before starting to return results."),
    session: Session = Depends(lambda: get_session("biokb")),
) -> Sequence[biokb_taxtree_models.Name]:
    """Endpoint to query the taxons in the biokb taxtree table using either the taxonomic ID or the scientific/common name of the taxon.
    """
    stmt: Select[Tuple[biokb_taxtree_models.Name]] = select(biokb_taxtree_models.Name)
    if tax_id is not None:
        stmt = stmt.where(biokb_taxtree_models.Name.tax_id == tax_id)
    if name is not None:
        stmt = stmt.where(biokb_taxtree_models.Name.name_txt.contains(name))
    return session.execute(stmt.limit(limit).offset(offset)).scalars().all()

#####################
###               ###
### Biokb WCVP    ### 
###               ###
#####################


@app.get(path="/biokb_wcvp/", tags=["BioKB_WCVP"])
async def check_biokb_wcvp_connection(
    session: Session = Depends(lambda: get_session("biokb"))
) -> dict[str, int]:
    """Endpoint to check if the connection to the biokb database is working by running a simple query on the wcvp plants table.
    """
    try:
        result: int = session.execute(select(func.count()).select_from(biokb_wcvp_models.Plant)).scalar() or 0
    except Exception as e:
        logger.error(f"Error connecting to biokb database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error connecting to biokb database. {e}",
        ) from e
    return {"WCVP Plant Count": result}

@app.get(path="/biokb_wcvp/import/", tags=["BioKB_WCVP"])
async def import_biokb_wcvp_data(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    force_download: bool = Query(default=False, description="Whether to force the re-download of the data even if it already exists."),
    delete_files: bool = Query(default=False, description="Whether to delete the downloaded files after importing."),
) -> dict[str, str]:
    """Endpoint to import data into the biokb wcvp database.
    Note: If there is no custom API Password and username defined in the .env file, the username and password will both be 'admin'"""
    try:
        biokb_wcvp_import_data(engine=get_engine("biokb"), force_download=force_download, delete_files=delete_files)
    except Exception as e:
        logger.error(f"Error importing biokb wcvp data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error importing biokb wcvp data. {e}",
        ) from e
    return {"message": "Successfully imported biokb wcvp data."}

@app.get(path="/biokb_wcvp/plants/", tags=["BioKB_WCVP"], response_model=None)
async def query_biokb_wcvp_plants(
    plant_id: int | None = Query(default=None, description="The WCVP ID of the plant to search for."),
    ipni_id: str | None = Query(default=None, description="The IPNI ID of the plant to search for."),
    tax_id: int | None = Query(default=None, description="The (NCBI) taxonomic ID of the plant to search for."),
    scientific_name: str | None = Query(default=None, description="The scientific name of the plant to search for."),
    geographic_area: str | None = Query(default=None, description="The geographic area where the plant is found to search for. This will search for geographic areas that contain the given query string, so it can be used for partial matches."),
    limit = Query(default=10, description="The maximum number of plants to return."),
    offset = Query(default=0, description="The number of plants to skip before starting to return results."),
    session: Session = Depends(lambda: get_session("biokb")),
) -> Sequence[biokb_wcvp_models.Plant]:
    """Endpoint to query the plants in the biokb wcvp table using either the WCVP ID, IPNI ID, taxonomic ID, scientific name or geographic area of the plant."""
    stmt: Select[Tuple[biokb_wcvp_models.Plant]] = select(biokb_wcvp_models.Plant)
    if plant_id is not None:
        stmt = stmt.where(biokb_wcvp_models.Plant.plant_name_id == plant_id)
    if ipni_id is not None:
        stmt = stmt.where(biokb_wcvp_models.Plant.ipni_id == ipni_id)
    if tax_id is not None:
        stmt = stmt.where(biokb_wcvp_models.Plant.tax_id == tax_id)
    if scientific_name is not None:
        stmt = stmt.where(biokb_wcvp_models.Plant.taxon_name.contains(scientific_name))
    if geographic_area is not None:
        stmt = stmt.where(biokb_wcvp_models.Plant.geographic_area.contains(geographic_area))
    return session.execute(stmt.limit(limit).offset(offset)).scalars().all()

@app.get(path="/biokb_wcvp/plants_by_location", tags=["BioKB_WCVP"], response_model=None)
async def query_biokb_wcvp_plants_by_location(
    code_l1: str | None = Query(default=None, description="The level 1 geographic code (e.g. continent) to search for. For Europe, this would be 1."),
    code_l2: str | None = Query(default=None, description="The level 2 geographic code (e.g. sub-contintenal regions) to search for. For Eastern Europe, this would be 14."),
    code_l3: str | None = Query(default=None, description="The level 3 geographic code (e.g. 'botanical countries') to search for. For Germany, this would be GER"),
    limit = Query(default=10, description="The maximum number of plants to return."),
    offset = Query(default=0, description="The number of plants to skip before starting to return results."),
    session: Session = Depends(lambda: get_session("biokb")),
) -> Sequence[RowMapping]:
    """Endpoint to query the plants in the biokb wcvp table by geographic location."""
    stmt: Select[Tuple[int | None, str, str | None, str | None, int, str | None, int | None, int | None, str | None, bool]] = select(
        biokb_wcvp_models.Plant.tax_id,
        biokb_wcvp_models.Plant.taxon_name,
        biokb_wcvp_models.Plant.geographic_area,
        biokb_wcvp_models.Plant.ipni_id,
        biokb_wcvp_models.Plant.plant_name_id,
        biokb_wcvp_models.Plant.powo_id,
        biokb_wcvp_models.Location.code_l1,
        biokb_wcvp_models.Location.code_l2,
        biokb_wcvp_models.Location.code_l3,
        biokb_wcvp_models.Location.location_doubtful).select_from(
            biokb_wcvp_models.Location).join(
                biokb_wcvp_models.Plant)
    if code_l1 is not None:
        stmt = stmt.where(biokb_wcvp_models.Location.code_l1 == code_l1)
    if code_l2 is not None:
        stmt = stmt.where(biokb_wcvp_models.Location.code_l2 == code_l2)
    if code_l3 is not None:
        stmt = stmt.where(biokb_wcvp_models.Location.code_l3 == code_l3)
    return session.execute(stmt.limit(limit).offset(offset)).mappings().all()

#####################
###               ###
### Ethnobot V1   ### 
###               ###
#####################

@app.get(path="/ethnobot_v1/download", tags=["Ethnobot V1"])
async def download_ethnobot_v1_data(
    force_download: bool = Query(default=False, description="Whether to re-download the data file even if it already exists, ensuring the newest version."),
) -> dict[str, str]:
    """Endpoint to download the ethnobotanical data from the Ethnobot V1 database into the data folder, and extract the database into the db folder. 
    
    The database is available as a database file directly, so we don't need to import anything"""
    dbi = DBImporter()
    try:
        if not force_download and os.path.exists(PATH_ETHNOBOT_V1_DB):
            return {"message": "Ethnobot V1 database file already exists. Set force=True to re-download and overwrite."}
        dbi._download(url=ETHNOBOT_V1_URL, dest=PATH_ETHNOBOT_V1_DB, force=force_download)
        return {"message": "Ethnobot V1 data in SQLITE database format downloaded successfully!"}
    except Exception as e:
        logger.error(f"Error downloading and loading Ethnobot V1 data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error downloading and loading Ethnobot V1 data. {e}",
        ) from e

@app.get(path="/ethnobot_v1/import_to_mysql", tags=["Ethnobot V1"])
async def import_ethnobot_v1_data_to_mysql(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    force_import: bool = Query(default=False, description="Whether to re-import the data into MySQL even if it already exists, ensuring the newest version.")
    ) -> dict[str, str]:
    """Endpoint to import the ethnobotanical data from the Ethnobot V1 database into a MySQL database. 
    This will use the MySQL connection string given in the CONNECTION_STR environment variable from the .env file, and will import the data into a database named according to the MYSQL_DATABASE variable in the .env file. 
    Note that this will require a running MySQL instance and a valid connection string with credentials to connect to it.
    Additional Note: If there is no custom API Password and username defined in the .env file, the username and password will both be 'admin'"""
    
    ethnobot_v1_session: Session = get_session("ethnobot_v1")
    mysql_session: Session = get_session("mysql")
    try:
        if not force_import:
            # Check if the data already exists in the MySQL database by running a simple query on the articles table
            with mysql_session.begin():
                # Try to query the database, if it fails (e.g. because the table doesn't exist yet), we can just ignore the error and proceed with the import
                try:
                    result = mysql_session.execute(select(func.count()).select_from(ethnobot_v1_models.Reference)).scalar() or 0
                except Exception as e:
                    logger.warning(f"Could not query MySQL database to check for existing data of ethnobot_v1. This is likely because the tables don't exist yet, which is expected if this is the first time importing. Proceeding with import. Error details: {e}")
                    result = 0
                if result > 0:
                    return {"message": "Ethnobot V1 data already exists in MySQL database. Set force_import=True to re-import and overwrite."}
        # If the data doesn't exist or force_import is True, we proceed with the import

        # First, we need to create all tables in the MySQL database according to the Ethnobot V1 models (if they don't already exist) or drop existing ones
        ethnobot_v1_Base.metadata.drop_all(bind=mysql_session.get_bind())
        ethnobot_v1_Base.metadata.create_all(bind=mysql_session.get_bind())
        # Then, we read all data from the SQLite version of ethnobot_v1
        with ethnobot_v1_session as source_session, mysql_session as target_session, target_session.begin():
            for table in ethnobot_v1_Base.metadata.sorted_tables:
                # We read all data from the source table
                rows: Sequence[RowMapping] = source_session.execute(select(table)).mappings().all()
                # Convert it to a dictionary format that can be inserted into the target table (so Pylance doesnt complain)
                rows_dict: list[dict[Any, Any]] = [dict(row) for row in rows]
                # And then we insert all data into the target table
                if rows:
                    target_session.execute(statement=table.insert(), params=rows_dict)
        return {"message": "Ethnobot V1 data imported into MySQL database successfully!"}
    except Exception as e:
        logger.error(f"Error importing Ethnobot V1 data into MySQL database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error importing Ethnobot V1 data into MySQL database. {e}",
        ) from e

@app.get(path="/ethnobot_v1/plants/traditional_usage", tags=["Ethnobot V1"], response_model=None)
async def get_traditional_usage_of_plants(
    session: Session = Depends(lambda: get_session("ethnobot_v1")),
    plant_name: str | None = Query(default=None, description="The name of the plant to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    limit: int = Query(default=10, description="The maximum number of plants to return."),
    offset: int = Query(default=0, description="The number of plants to skip before starting to return results."),

) -> Sequence[RowMapping]:
    """Endpoint to get the traditional usage of plants in the ethnobot v1 database using the given plant name."""
    
    # Since Ethnobot v1 has a very weird structure, we first have to join species with plant_specimen and then via an association table to the traditional uses, which we can then join with the usage_type table to get the actual traditional usage of the plant.

    stmt: Select[Tuple[str, str, str, str]] = select(
        ethnobot_v1_models.Species.scientific_name,
        ethnobot_v1_models.TraditionalUsage.usage_term,
        ethnobot_v1_models.TraditionalUsage.ontology_id,
        ethnobot_v1_models.UsageType.usage_type,
    ).select_from(
        ethnobot_v1_models.Species
    ).join(
        ethnobot_v1_models.PlantSpecimen.traditional_usages # PlantSpecimen -> TraditionalUsage (via association table)
    ).join(
        ethnobot_v1_models.TraditionalUsage.usage_type # TraditionalUsage -> UsageType (via foreign key relationship)
    )

    if plant_name is not None:
        stmt = stmt.where(ethnobot_v1_models.Species.scientific_name.contains(plant_name))

    # Select only distinct rows (can be duplicates due to the joins), but still return all columns
    stmt = stmt.distinct()

    return session.execute(stmt.limit(limit).offset(offset)).mappings().all()


#####################
###               ###
### Ethnobot V2   ### 
###               ###
#####################


@app.get(path="/ethnobot_v2/download", tags=["Ethnobot V2"])
async def download_ethnobot_v2_data(
    force_download: bool = Query(default=False, description="Whether to re-download the data file even if it already exists, ensuring the newest version."),
    delete_zip: bool = Query(default=True, description="Whether to delete the downloaded zip file after extracting the database file from it.")
) -> dict[str, str]:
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
            dbi._download(url=ETHNOBOT_URL, dest=PATH_ETHNOBOT_ZIP, force=force_download)
            # Extract the zip file into the same directory
            with zipfile.ZipFile(file=PATH_ETHNOBOT_ZIP, mode='r') as zip_ref:
                zip_ref.extractall(path=PATH_DB_FOLDER)
            # Afterwards, delete the zip file if it was given to the API query (default to True)
            if delete_zip:
                os.remove(path=PATH_ETHNOBOT_ZIP)
            return {"message": "Ethnobot V2 data in SQLITE database format downloaded successfully!"}
    except Exception as e:
        logger.error(f"Error downloading and loading Ethnobot V2 data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error downloading and loading Ethnobot V2 data. {e}",
        ) from e


@app.get(path="/ethnobot_v2/import_to_mysql", tags=["Ethnobot V2"])
async def import_ethnobot_v2_data_to_mysql(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    force_import: bool = Query(default=False, description="Whether to re-import the data into MySQL even if it already exists, ensuring the newest version.")
) -> dict[str, str]:
    """Endpoint to import the ethnobotanical data from the Ethnobot V2 database into a MySQL database. 
    This will use the MySQL connection string given in the CONNECTION_STR environment variable from the .env file, and will import the data into a database named according to the MYSQL_DATABASE variable in the .env file. 
    Note that this will require a running MySQL instance and a valid connection string with credentials to connect to it.
    Additional Note: If there is no custom API Password and username defined in the .env file, the username and password will both be 'admin'"""
    
    ethnobot_v2_session: Session = get_session("ethnobot_v2")
    mysql_session: Session = get_session("mysql")
    try:
        if not force_import:
            # Check if the data already exists in the MySQL database by running a simple query on the articles table
            with mysql_session.begin():
                # Try to query the database, if it fails (e.g. because the table doesn't exist yet), we can just ignore the error and proceed with the import
                try:
                    result = mysql_session.execute(select(func.count()).select_from(ethnobot_v2_models.Article)).scalar() or 0
                except Exception as e:
                    logger.warning(f"Could not query MySQL database to check for existing data of ethnobot_v2. This is likely because the tables don't exist yet, which is expected if this is the first time importing. Proceeding with import. Error details: {e}")
                    result = 0
                if result > 0:
                    return {"message": "Ethnobot V2 data already exists in MySQL database. Set force_import=True to re-import and overwrite."}
        # If the data doesn't exist or force_import is True, we proceed with the import
        
        # First, we need to create all tables in the MySQL database according to the Ethnobot V1 models (if they don't already exist) or drop existing ones
        ethnobot_v2_Base.metadata.drop_all(bind=mysql_session.get_bind())
        ethnobot_v2_Base.metadata.create_all(bind=mysql_session.get_bind())

        # Then, we read all data from the SQLite version of ethnobot_v2
        with ethnobot_v2_session as source_session, mysql_session as target_session, target_session.begin():
            for table in ethnobot_v2_Base.metadata.sorted_tables:
                # We read all data from the source table
                rows: Sequence[RowMapping] = source_session.execute(select(table)).mappings().all()
                # Convert it to a dictionary format that can be inserted into the target table (so Pylance doesnt complain)
                rows_dict: list[dict[Any, Any]] = [dict(row) for row in rows]
                # And then we insert all data into the target table
                if rows:
                    target_session.execute(statement=table.insert(), params=rows_dict)
        return {"message": "Ethnobot V2 data imported into MySQL database successfully!"}
    except Exception as e:
        logger.error(f"Error importing Ethnobot V2 data into MySQL database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error importing Ethnobot V2 data into MySQL database. {e}",
        ) from e
        
    
@app.get(path="/ethnobot_v2/articles/", tags=["Ethnobot V2"], response_model=None)
async def search_ethnobot_v2_articles(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    pmcid: int | None = Query(default=None, description="The PubMed Central ID (PMCID) of the article to search for."),
    pmid: int | None = Query(default=None, description="The PubMed ID (PMID) of the article to search for."),
    doi: str | None = Query(default=None, description="The DOI of the article to search for."),
    journal_id: int | None = Query(default=None, description="The journal ID of the article to search for."),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

) -> Sequence[ethnobot_v2_models.Article]:
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters: dict[str, Any] = {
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

@app.get(path="/ethnobot_v2/journals/", tags=["Ethnobot V2"], response_model=None)
async def search_ethnobot_v2_journals(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    id: int | None = Query(default=None, description="The ID of the journal to search for."),
    nlm_ta: str | None = Query(default=None, description="The NLM Title Abbreviation of the journal to search for. (see https://www.ncbi.nlm.nih.gov/nlmcatalog/journals for more information)"),
    limit: int = Query(default=10, description="The maximum number of journals to return."),
    offset: int = Query(default=0, description="The number of journals to skip before starting to return results."),

) -> Sequence[ethnobot_v2_models.Journal]:
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters: dict[str, Any] = {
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

@app.get(path="/ethnobot_v2/tables/", tags=["Ethnobot V2"], response_model=None)
async def search_ethnobot_v2_tables(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    table_id: int | None = Query(default=None, description="The ID of the table to search for."),
    pmcid: int | None = Query(default=None, description="The PubMed Central ID (PMCID) of the article to search for."),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

) -> Sequence[ethnobot_v2_models.TableInArticle]:
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters: dict[str, int | None] = {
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

@app.get(path="/ethnobot_v2/plants/", tags=["Ethnobot V2"], response_model=None)
async def search_ethnobot_v2_plants(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    plant_name: str | None = Query(default=None, description="The name of the plant to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    ipni_id: str | None = Query(default=None, description="The IPNI ID of the plant to search for. Note that this searched for IPNI IDs that are contained in the database, so it can also return results for non-exact matches, e.g. if the given IPNI ID is a substring of the IPNI ID in the database. (example: searching for '92939-1' will also return '292939-1')"),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

) -> Sequence[ethnobot_v2_models.TableDiseaseTaxon]:
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters: dict[str, str | None] = {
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

@app.get(path="/ethnobot_v2/plants/with_tables_and_diseases/", tags=["Ethnobot V2"], response_model=None)
async def search_ethnobot_v2_plants_with_tables_and_diseases(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    plant_name: str | None = Query(default=None, description="The name of the plant to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    ipni_id: str | None = Query(default=None, description="The IPNI ID of the plant to search for. Note that this searched for IPNI IDs that are contained in the database, so it can also return results for non-exact matches, e.g. if the given IPNI ID is a substring of the IPNI ID in the database. (example: searching for '92939-1' will also return '292939-1')"),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

) -> Sequence[RowMapping]:
    
    # Start with a select on TableInArticle, joined with TableDiseaseTaxon to query on actual columns
    stmt: Select[Tuple[ethnobot_v2_models.TableInArticle]] = select(ethnobot_v2_models.TableInArticle).join(ethnobot_v2_models.TableDiseaseTaxon)
    
    # Filter by plant name or IPNI ID if provided
    if plant_name is not None:
        stmt = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.taxon.contains(plant_name))
    if ipni_id is not None:
        stmt = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.ipni.contains(ipni_id))
    
    # # Select only Article ID and table ID columns to avoid overly long html outputs (important to use maintain_column_froms to not remove the column names)
    filtered_stmt: Select[Tuple[int, str, str, str, int]] = stmt.with_only_columns(
        ethnobot_v2_models.TableDiseaseTaxon.table_id, 
        ethnobot_v2_models.TableDiseaseTaxon.taxon,
        ethnobot_v2_models.TableDiseaseTaxon.ipni,
        ethnobot_v2_models.TableDiseaseTaxon.disease,
        ethnobot_v2_models.TableInArticle.article_id,
        maintain_column_froms=True)

    # # Use distinct to avoid duplicate TableInArticle rows when multiple diseases match
    filtered_stmt = filtered_stmt.distinct()
    
    # We also need to use .mappings() instead of .scalars() here, since the result is not dict-like anymore
    return session.execute(filtered_stmt.limit(limit).offset(offset)).mappings().all()

@app.get(path="/ethnobot_v2/diseases/", tags=["Ethnobot V2"], response_model=None)
async def search_ethnobot_v2_diseases(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    disease_name: str | None = Query(default=None, description="The name of the disease to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),
) -> Sequence[ethnobot_v2_models.TableDiseaseTaxon]:

    stmt: Select[Tuple[ethnobot_v2_models.TableDiseaseTaxon]] = select(ethnobot_v2_models.TableDiseaseTaxon)

    if disease_name is not None:
        stmt = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.disease.contains(disease_name))

    return session.execute(stmt.limit(limit=limit).offset(offset)).scalars().all()

@app.get(path="/ethnobot_v2/diseases/with_plants_and_articles/", tags=["Ethnobot V2"], response_model=None)
async def search_ethnobot_v2_diseases_with_plants_and_articles(
    session: Session = Depends(lambda: get_session("ethnobot_v2")),
    disease_name: str | None = Query(default=None, description="The name of the disease to search for. Note that this is not necessarily a standardized name, and can contain typos and other errors from the original articles."),
    limit: int = Query(default=10, description="The maximum number of articles to return."),
    offset: int = Query(default=0, description="The number of articles to skip before starting to return results."),

) -> Sequence[RowMapping]:
    
    # Define the possible filters to search by (excluded the abstract and title for now since they are tedious to input, not indexed and would require a full table scan)
    filters: dict[str, str | None] = {
        "disease": disease_name
    }
    # First, we basically set the statement to select everything and join it with Table in Article to also get the associated article ID
    stmt: Select[Tuple[ethnobot_v2_models.TableDiseaseTaxon, int, int, str]] = select(
        ethnobot_v2_models.TableDiseaseTaxon, 
        ethnobot_v2_models.TableInArticle.id.label("table_id"), 
        ethnobot_v2_models.Article.pmcid, 
        ethnobot_v2_models.Article.doi).select_from(ethnobot_v2_models.TableDiseaseTaxon).join(ethnobot_v2_models.TableInArticle).join(ethnobot_v2_models.Article)

    if disease_name is not None:
        stmt = stmt.where(ethnobot_v2_models.TableDiseaseTaxon.disease.contains(disease_name))

    return session.execute(stmt.limit(limit=limit).offset(offset)).mappings().all()