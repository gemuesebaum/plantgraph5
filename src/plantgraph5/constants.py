from pathlib import Path
import urllib.request

NCBI_TAXONOMY_URL = "https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/taxdmp.zip"

ETHNOBOT_V1_URL = "https://owncloud.scai.fraunhofer.de/s/WPSBKHrMr9DxR82/download"

REACTOME_DB_URL = "https://download.reactome.org/95/databases/gk_current.sql.gz"


PATH_PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
PATH_DATA_FOLDER: Path = PATH_PROJECT_ROOT / "data"

PATH_DB_FOLDER = PATH_PROJECT_ROOT / "db"
PATH_ETHNOBOT_V1_DB = PATH_DB_FOLDER / "ethnobot_v1.db"
    
PATH_TURTLES_FOLDER = PATH_PROJECT_ROOT / "turtles"

PATH_NCBI_TAXONOMY_ZIP: Path = PATH_DATA_FOLDER / "taxdmp.zip"






# I thought we could make a section or maybe a dedicated .py file 
# for setting up the whole project. So that all essential folders like
# data/, db/, etc. are created 

if not PATH_DATA_FOLDER.exists():
    PATH_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
if not PATH_TURTLES_FOLDER.exists():
    PATH_TURTLES_FOLDER.mkdir(parents=True, exist_ok=True)
