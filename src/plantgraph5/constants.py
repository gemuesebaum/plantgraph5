from pathlib import Path
import os

NCBI_TAXONOMY_URL = "https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/taxdmp.zip"

#ETHNOBOT_V1_URL = "https://owncloud.scai.fraunhofer.de/s/WPSBKHrMr9DxR82/download"
ETHNOBOT_URL = "https://owncloud.scai.fraunhofer.de/s/aFMH2FsNfg3JtD8/download" # new link

REACTOME_DB_URL = "https://download.reactome.org/95/databases/gk_current.sql.gz" 

GO_URL = "http://purl.obolibrary.org/obo/go/go.obo"

CHEMICAL_REPRESENTATION_CHEMBL_TSV_URL = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_36/chembl_36_chemreps.txt.gz"
FINGERPRINTS_URL = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_36/chembl_36.fps.gz"
COCONUT_CSV_URL = "https://coconut.s3.uni-jena.de/prod/downloads/2026-01/coconut_csv-01-2026.zip"


#MYSQL_CONN_STR = "mysql+pymysql://biokb_user:biokb_passwd@localhost:3306/biokb"

# change done so that it works from within the docker container. 
# The hostname "mysql" refers to the mysql service defined in docker-compose.yml, 
# which runs the MySQL server. When running outside of Docker, you can use "localhost" instead.
MYSQL_CONN_STR = "mysql+pymysql://biokb_user:biokb_passwd@mysql:3306/biokb" 
MYSQL_CONN_STR_NO_FK = (
    MYSQL_CONN_STR+"?init_command=SET+SESSION+FOREIGN_KEY_CHECKS=0"
)

MYSQL_CONTAINER = "mysql"
MYSQL_ROOT_PASSWORD = "root_passwd"


HOME_DIR = Path().home()

PATH_BIOKB = HOME_DIR / ".biokb"
PATH_BIOKB_CHEBI = PATH_BIOKB / "chebi"


PATH_PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
PATH_DATA_FOLDER: Path = PATH_PROJECT_ROOT / "data"

PATH_DOCKER_COMPOSE: Path = PATH_PROJECT_ROOT / "docker-compose.yml"

PATH_GO_FILE = PATH_DATA_FOLDER / "go.obo"


PATH_COCONUT_CSV_ZIP =  PATH_DATA_FOLDER / "coconut_csv-01-2026.zip"
PATH_COCONUT_CSV_FILE =  PATH_DATA_FOLDER / "coconut_csv-01-2026.csv"

PATH_DB_FOLDER = PATH_PROJECT_ROOT / "db"
#PATH_ETHNOBOT_V2_DB = PATH_DB_FOLDER / "ethnobot_v2.db"


PATH_ETHNOBOT_ZIP = PATH_DATA_FOLDER / "prog_lab2.zip"
PATH_ETHNOBOT_DB = PATH_DATA_FOLDER / "prog_lab2.db"

    
PATH_TURTLES_FOLDER = PATH_PROJECT_ROOT / "turtles"
PATH_NCBI_TAXONOMY_ZIP: Path = PATH_DATA_FOLDER / "taxdmp.zip"


AUTH_NEO4J = ("neo4j","neo4j_password")
URI_NEO4J = "bolt://localhost:7687"


MYSQL_CONN_DB = "mysql:///" + os.path.join(PATH_PROJECT_ROOT, "plantgraph5.db")

# OwnCloud DAV base URL for downloading the biokb db zips. The full URL for each source is this base + the zip filename specified in SourceSpec.
OWNCLOUD_DAV_BASE = "https://owncloud.scai.fraunhofer.de/public.php/dav/files/pDrekJnr3sRpfWz/"
DB_REGISTRY = {
    "ethnobot": PATH_DATA_FOLDER / "ethnobot.db",
    "brenda": PATH_DATA_FOLDER / "brenda.db",
    "chebi": PATH_DATA_FOLDER / "chebi.db",
    "wcvp": PATH_DATA_FOLDER / "wcvp.db",
    "cmaup": PATH_DATA_FOLDER / "cmaup.db",
    "taxtree": PATH_DATA_FOLDER / "taxtree.db",
}

#! Remove if chembl not included in final Knowledge graph
PATH_CHEMICAL_REPRESENTATTION_FILE_ZIP =  PATH_DATA_FOLDER / "chembl_36_chemreps.txt.gz"
PATH_CHEMICAL_REPRESENTATTION_FILE =  PATH_DATA_FOLDER / "chembl_36_chemreps.txt"

PATH_FINGERPRINTS_CHEMBL_ZIP =  PATH_DATA_FOLDER / "chembl_36.fps.gz"
PATH_FINGERPRINTS_CHEMBL_FILE =  PATH_DATA_FOLDER / "chembl_36.fps"

PATH_GENERATED_FINGERPRINTS =  PATH_DATA_FOLDER / "generated_fingerprints.fps"


DB_NAMES_WORKING = ["chebi", "coconut", "ipni", "taxtree"]
DB_NAMES_ALL = ["chebi", "coconut", "ipni", "taxtree", "wcvp"]



WOUND_RELATED_KEYWORDS_FOR_REGEX = [
            "hemostasis",
            "granulation",
            "epithelialization",
            "re-epithelialization",
            "tissue repair",
            "tissue regeneration",
            "scar",
            "angiogenesis",
            "fibroblast",
            "extracellular matrix",
            "angiogenesis",
            "cell proliferation"
        ]

# I thought we could make a section or maybe a dedicated .py file 
# for setting up the whole project. So that all essential folders like
# data/, db/, etc. are created 
# We need to ensure that referenced dirs are set up before usage
# Advantage of doing it here: Folders are created the second any constant is imported
# Disadvantage if no constant iis imported the Folders are not created

if not PATH_DATA_FOLDER.exists():
    PATH_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
if not PATH_TURTLES_FOLDER.exists():
    PATH_TURTLES_FOLDER.mkdir(parents=True, exist_ok=True)
if not PATH_DB_FOLDER.exists():
    PATH_DB_FOLDER.mkdir(parents=True, exist_ok=True)
