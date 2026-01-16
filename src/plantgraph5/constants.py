from pathlib import Path

NCBI_TAXONOMY_URL = "https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/taxdmp.zip"

ETHNOBOT_V1_URL = "https://owncloud.scai.fraunhofer.de/s/WPSBKHrMr9DxR82/download"

REACTOME_DB_URL = "https://download.reactome.org/95/databases/gk_current.sql.gz"

GO_URL = "http://purl.obolibrary.org/obo/go/go.obo"

CHEMICAL_REPRESENTATION_CHEMBL_TSV_URL = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_36/chembl_36_chemreps.txt.gz"
FINGERPRINTS_URL = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_36/chembl_36.fps.gz"
COCONUT_CSV_URL = "https://coconut.s3.uni-jena.de/prod/downloads/2026-01/coconut_csv-01-2026.zip"


PATH_PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
PATH_DATA_FOLDER: Path = PATH_PROJECT_ROOT / "data"




PATH_GO_FILE = PATH_DATA_FOLDER / "go.obo"


PATH_CHEMICAL_REPRESENTATTION_FILE_ZIP =  PATH_DATA_FOLDER / "chembl_36_chemreps.txt.gz"
PATH_CHEMICAL_REPRESENTATTION_FILE =  PATH_DATA_FOLDER / "chembl_36_chemreps.txt"

PATH_FINGERPRINTS_CHEMBL_ZIP =  PATH_DATA_FOLDER / "chembl_36.fps.gz"
PATH_FINGERPRINTS_CHEMBL_FILE =  PATH_DATA_FOLDER / "chembl_36.fps"

PATH_COCONUT_CSV_ZIP =  PATH_DATA_FOLDER / "coconut_csv-01-2026.zip"
PATH_COCONUT_CSV_FILE =  PATH_DATA_FOLDER / "coconut_csv-01-2026.csv"

PATH_DB_FOLDER = PATH_PROJECT_ROOT / "db"
PATH_ETHNOBOT_V1_DB = PATH_DB_FOLDER / "ethnobot_v1.db"

    
PATH_TURTLES_FOLDER = PATH_PROJECT_ROOT / "turtles"
PATH_NCBI_TAXONOMY_ZIP: Path = PATH_DATA_FOLDER / "taxdmp.zip"


AUTH_NEO4J = ("neo4j","neo4j_password")
URI_NEO4J = "bolt://localhost:7687"









WOUND_RELATED_KEYWORRDS_FOR_REGEX = [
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

if not PATH_DATA_FOLDER.exists():
    PATH_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
if not PATH_TURTLES_FOLDER.exists():
    PATH_TURTLES_FOLDER.mkdir(parents=True, exist_ok=True)
if not PATH_DB_FOLDER.exists():
    PATH_DB_FOLDER.mkdir(parents=True, exist_ok=True)
