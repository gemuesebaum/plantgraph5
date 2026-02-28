![plantgraph5](docs/imgs/logo_readme.png)
---
# Plant Graph 5
- This is a python library presenting a computational framework for identifying Mediterranean plant metabolites as potential drug candidates for wound healing. It integrates ethnobotanical, metabolomic, taxonomic, and biomedical data from multiple curated sources into a unified Neo4j knowledge graph, linking plants, their secondary metabolites, human protein targets, and wound healing pathways.
---
## Features

PlantGraph5 allows you to:

1. Import and stage ethnobotanical and biomedical datasets into a relational MySQL database
2. Filter plant records for wound-healing relevance using keyword matching and semantic similarity (not sure if this is accurate)
3. Export harmonized entities and relations as RDF/Turtle files
4. Load Turtle triples into a Neo4j knowledge graph for Cypher-based analysis
5. Explore the graph via Neo4j Browser and phpMyAdmin
6. Optional FastAPI service for querying Gene Ontology terms and ethnobotanical data, with a configurable database backend.

To provide this, PlantGraph5:

- Implements a three-stage ETL pipeline (Extract → Transform → Load)
- Uses SQLAlchemy ORM for structured relational access
- Serializes data as RDF triples with RDFLib, with consistent URI namespacing
- Loads triples into Neo4j via `rdflib-neo4j`, enforcing `Resource.uri` uniqueness
- Deploys all services via a Podman Compose stack for reproducibility

---

## Project Structure
```mermaid
flowchart TD
  SRC["OwnCloud DAV share + public resources (NCBI/GO/...)"]
  subgraph S["Podman Compose stack"]
    MYSQL["MySQL (biokb)\nmysql:8.4.0 · port 3306"]
    PMA["phpMyAdmin\nport 8081"]
    NEO["Neo4j\nports 7474 (Browser) · 7687 (Bolt)"]
  end
  BIOKB["BioKB import + TTL export\nnotebook-driven · outputs: ttls.zip"]
  LOADER["Neo4j Turtle loader\nrdflib-neo4j · constraint: Resource.uri unique"]
  OUT["PlantGraph5 knowledge graph\nCypher queries · Neo4j Browser"]
  SRC --> BIOKB
  BIOKB --> MYSQL
  MYSQL --> BIOKB
  BIOKB --> LOADER
  LOADER --> NEO
  NEO --> OUT
  MYSQL --> PMA
```
  

- Input data, including ethnobotanical records, NCBI taxonomy dumps, Gene Ontology files, and metabolomic datasets (e.g. COCONUT), is retrieved from an OwnCloud WebDAV share and public endpoints, then staged into MySQL. 
- Ethnobotanical entries are filtered for wound-healing relevance, mapped to NCBI taxonomy IDs, and serialized as RDF/Turtle (`ttls.zip`). These are then loaded into Neo4j via `rdflib-neo4j`, producing the knowledge graph.  
- The resulting **PlantGraph5** knowledge graph links Mediterranean plants, their secondary metabolites, human protein targets, and wound healing pathways, and is queryable via Cypher through the Neo4j Browser.
---

### Services (Podman Compose Stack)

| Service | Image | Port(s) | Credentials |
|---|---|---|---|
| MySQL | `mysql:8.4.0` | `3306` | `MYSQL_USER=pg5_user` / `MYSQL_PASSWORD=pg5_password` |
| phpMyAdmin | `phpmyadmin:5.2.1` | `8081` | — |
| Neo4j | `neo4j:5.26.14` | `7474` (Browser), `7687` (Bolt) | `NEO4J_AUTH=neo4j/neo4j_password` |

---

## Requirements

- Python ≥ 3.12
- Podman (or Docker) with Compose

Key libraries:

| Package | Purpose |
|---|---|
| `sqlalchemy` | ORM for relational access and ETL extraction |
| `pandas` | Data manipulation |
| `rdflib` | RDF/Turtle serialization |
| `rdflib-neo4j` ≥ 1.1 | Neo4j RDF store backend |
| `neo4j` | Neo4j Python driver (Bolt) |
| `spacy` | Semantic filtering of ethnobotanical records |
| `tqdm` | Progress reporting during import |

Domain-specific BioKB packages (`biokb-chebi`, `biokb-coconut`, `biokb-ipni`, `biokb-wcvp`, `biokb-taxtree`) are pulled directly from Git repositories as `uv` sources for consistent versioning.

---
## Installation

**1. Clone the repository**

```bash
git clone https://gitlab.uni-bonn.de/bit/plab2/25/group_projects/plantgraph5.git
cd plantgraph5
```

**2. Install dependencies**

If [uv](https://docs.astral.sh/uv/) is installed:

```bash
uv venv
source .venv/bin/activate
uv sync
```

Otherwise:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install .
```

**3. Set up environment variables**

```bash
cp .env_template .env
```

Default credentials are pre-configured for this course project. Adjust `.env` only if you change them.

**4. Start the Podman Compose stack**

```bash
podman-compose up --build -d
```

This launches MySQL, phpMyAdmin, and Neo4j with persistent volumes. Wait a few seconds for services to initialize before running the pipeline.

To stop:

```bash
podman-compose stop
```

To restart:

```bash
podman-compose start
```

---


If you run into any issues running the notebooks, ensure a clean set up (remove all containers and volumes) and run the following command:

```bash
podman-compose --env-file .env_template up -d
```

---

## Usage

The pipeline is executed by running the notebooks in `notebooks/` in sequence.

### Step 1: Import data and export Turtle files

Open and run the import notebook. This stages data into MySQL (`biokb`) and exports `ttls.zip` containing RDF/Turtle files.

### Step 2: Load Turtle files into Neo4j

Open and run the loader notebook. This connects to Neo4j via Bolt (`bolt://localhost:7687`), creates the `Resource.uri` uniqueness constraint, and loads all Turtle files from `ttls.zip`.

### Step 3: Explore the knowledge graph

Open Neo4j Browser at http://localhost:7474 (user/password: `neo4j/neo4j_password`)

Example Cypher query:

```cypher
MATCH (p:Resource)-[:HAS_TRADITIONAL_USAGE]->(u:Resource)
RETURN p, u
LIMIT 25
```

Validate the import with:

```cypher
MATCH (n) RETURN labels(n), count(n) ORDER BY count(n) DESC
```

phpMyAdmin is available at http://localhost:8081 for direct database inspection.


---
### API service (optional)

- PlantGraph5 includes a small FastAPI application that exposes read-only endpoints for selected datasets (e.g. GO terms and ethnobotanical records). By default, the API connects to a local SQLite database used by the BioKB libraries, but this can be overridden by setting the CONNECTION_STR environment variable to any valid SQLAlchemy connection string (e.g. MySQL). The API is optional and independent of the core ETL pipeline.

To use MySQL instead, set the `CONNECTION_STR` environment variable before starting the server:

```bash
export CONNECTION_STR="mysql+pymysql://user:password@host:port/database"
```

Or for the Podman Compose stack:

```bash
export CONNECTION_STR="mysql+pymysql://biokb_user:biokb_passwd@localhost:3306/biokb"
```

### Running Tests

- Tests are implemented to verify that each BioKB library works correctly and can be run independently without a running Podman instance or any external services.

- By default, the API uses a local SQLite database for queries. However, if a `.env` file exists with a `CONNECTION_STR` set to a MySQL connection string, the API will use that instead. If your tests are failing, check the following:
  - If you have a `.env` with a MySQL `CONNECTION_STR`, make sure your MySQL instance is running
  - Make sure your ethnobotanical data has been imported into MySQL before running tests
  - To use the default SQLite database, either remove the `CONNECTION_STR` from `.env` or
  delete the `.env` file entirely

## Dependencies
Dependencies are managed via `pyproject.toml`. See the file for the full list of required packages.


## Data sources

| Source | Type | URL |
|---|---|---|
| COCONUT | Plant metabolites | https://coconut.naturalproducts.net |
| ChEBI | Chemical entities & ontology | https://www.ebi.ac.uk/chebi |
| BRENDA | Enzyme & reaction data | https://www.brenda-enzymes.org |
| NCBI Taxonomy | Taxonomic identifiers | https://ftp.ncbi.nlm.nih.gov/pub/taxonomy |
| Gene Ontology (GO) | Biological process annotations | https://geneontology.org |
| IPNI | Plant name identifiers | https://www.ipni.org |
| WCVP | Accepted plant names & distribution | https://wcvp.science.kew.org |
| Ethnobotanical DB | Traditional medicinal use records | (OwnCloud DAV share) |

---

## Authors
- Arianna Zuanazzi
- David Buchmann
- Maryam Mounad
- Nuriye Solcan Teknekaya
- Paul Korte
  
---
## License

This project is licensed under the MIT License


