from pathlib import Path
import os

NCBI_TAXONOMY_URL = "https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/taxdmp.zip"

ETHNOBOT_V1_URL = "https://owncloud.scai.fraunhofer.de/s/WPSBKHrMr9DxR82/download"
ETHNOBOT_URL = "https://owncloud.scai.fraunhofer.de/s/aFMH2FsNfg3JtD8/download"

REACTOME_DB_URL = "https://download.reactome.org/95/databases/gk_current.sql.gz"

GO_URL = "http://purl.obolibrary.org/obo/go/go.obo"

COCONUT_CSV_URL = "https://coconut.s3.uni-jena.de/prod/downloads/2026-01/coconut_csv-01-2026.zip"


#MYSQL_CONN_STR = "mysql+pymysql://biokb_user:biokb_passwd@localhost:3306/biokb"
# change done so that it works from within the docker container. The hostname "mysql" refers to the mysql service defined in docker-compose.yml, which runs the MySQL server. When running outside of Docker, you can use "localhost" instead.
MYSQL_CONN_STR = "mysql+pymysql://biokb_user:biokb_passwd@mysql:3306/biokb" 
MYSQL_CONN_STR_NO_FK = (
    MYSQL_CONN_STR+"?init_command=SET+SESSION+FOREIGN_KEY_CHECKS=0"
)

# Note: this importer is designed for the specific structure of the biokb db zips, 
# which contain a single .db file with a name like {source}_biokb.db. 
# It extracts that inner .db and stages all its tables to MySQL with raw_{source}__{table} names.
OWNCLOUD_DAV_BASE = "https://owncloud.scai.fraunhofer.de/public.php/dav/files/pDrekJnr3sRpfWz/"

MYSQL_CONTAINER = "mysql"
MYSQL_ROOT_PASSWORD = "root_passwd"

SQLITE_BIOKB_CONN_STR = "sqlite:///" + os.path.join(Path.home(), ".biokb", "biokb.db")

HOME_DIR: Path = Path().home()

PATH_BIOKB: Path = HOME_DIR / ".biokb"
PATH_BIOKB_CHEBI: Path = PATH_BIOKB / "chebi"


PATH_PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
PATH_DATA_FOLDER: Path = PATH_PROJECT_ROOT / "data"

PATH_DOCKER_COMPOSE: Path = PATH_PROJECT_ROOT / "docker-compose.yml"

PATH_GO_FILE: Path = PATH_DATA_FOLDER / "go.obo"


PATH_COCONUT_CSV_ZIP: Path =  PATH_DATA_FOLDER / "coconut_csv-01-2026.zip"
PATH_COCONUT_CSV_FILE: Path =  PATH_DATA_FOLDER / "coconut_csv-01-2026.csv"

PATH_DB_FOLDER = PATH_PROJECT_ROOT / "dbs"

PATH_GO_DB: Path = PATH_DB_FOLDER / "go_terms.db"

PATH_ETHNOBOT_V1_DB: Path = PATH_DB_FOLDER / "ethnobot_v1.db"
SQLITE_ETHNOBOT_V1_CONN_STR = "sqlite:///" + str(PATH_ETHNOBOT_V1_DB)


PATH_ETHNOBOT_ZIP: Path = PATH_DATA_FOLDER / "prog_lab2.zip"
PATH_ETHNOBOT_DB: Path = PATH_DB_FOLDER / "prog_lab2.db"
SQLITE_ETHNOBOT_CONN_STR = "sqlite:///" + str(PATH_ETHNOBOT_DB)

    
PATH_TURTLES_FOLDER: Path = PATH_PROJECT_ROOT / "turtles"
PATH_NCBI_TAXONOMY_ZIP: Path = PATH_DATA_FOLDER / "taxdmp.zip"


AUTH_NEO4J = ("neo4j","neo4j_password")
URI_NEO4J = "bolt://localhost:7687"


MYSQL_CONN_DB: str = "mysql+pymysql://pg5_user:pg5_password@localhost:3306/plantgraph5"


DB_NAMES_WORKING: list[str] = ["chebi", "coconut", "ipni", "taxtree"]
DB_NAMES_ALL: list[str] = ["chebi", "coconut", "ipni", "taxtree", "wcvp"]


KEYWORDS_REGEX_ETHNOBOT_V1: list[str] = ["skin", "wound"]

WOUND_RELATED_KEYWORDS_FOR_REGEX: list[str] = [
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

URL_ID_WCVP = "jyJt3BstE7ENcei"
URL_ID_TAXTREE = "5bBA4KWTDYpGw75"
URL_ID_COCONUT = "j2WYLGGTXttykK6"
URL_ID_CMAUP = "YKiHHbxc2GB2yjZ"
URL_ID_BRENDA = "HRsreXAGYGxXtCp"
URL_ID_CHEBI = "fY54gmoxE4G58cr"


LABEL_WCVP = "DbWCVP"
LABEL_TAXTREE = "DbNCBITaxTree"
LABEL_COCONUT = "DbCoconut"
LABEL_CMAUP = "DbCmaup"
LABEL_BRENDA = "DbBRENDA"
LABEL_CHEBI = "DbChEBI"


GO_ROOTS: set[str] = {"GO:0008150", "GO:0003674", "GO:0005575"}

LABEL_TRADITIONAL_USAGE = "TraditionalUsage"
LABEL_IMPORTANCE_STATISTIC = "ImportanceStatistic"
LABEL_GO_TERM = "GoTerm"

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
