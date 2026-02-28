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

This command starts **MySQL**, **phpMyAdmin**, and **Neo4j** with persistent volumes. Wait a few seconds for services to initialize before running the pipeline.


To stop:

```bash
podman-compose stop
```

To restart:

```bash
podman-compose start
```

If you run into any issues running the notebooks, ensure a clean set up (remove all containers and volumes) and run the following command:

```bash
podman-compose --env-file .env_template up -d
```


> Note: Volume paths, environment variables, and other configuration details are defined in the **docker-compose.yml** file. For customizing persistent storage, database names, users, or passwords, please refer to that file.


## Services (Podman Compose Stack)
| Service | Image | Port(s) | Credentials |
|---|---|---|---|
| MySQL | `mysql:8.4.0` | `3306` | `MYSQL_USER=pg5_user` / `MYSQL_PASSWORD=pg5_password` |
| phpMyAdmin | `phpmyadmin:5.2.1` | `8081` | — |
| Neo4j | `neo4j:5.26.14` | `7474` (Browser), `7687` (Bolt) | `NEO4J_AUTH=neo4j/neo4j_password` |



## Requirements

- Python ≥ 3.12
- Podman (or Docker) with Compose

### Key Libraries

| Package | Purpose |
|---------|---------|
| `sqlalchemy` | ORM for relational access and ETL extraction |
| `pandas` | Data manipulation |
| `rdflib` | RDF/Turtle serialization |
| `rdflib-neo4j` | Neo4j RDF store backend |
| `neo4j` | Neo4j Python driver (Bolt) |
| `fastapi` | RESTful API framework |
| `uvicorn` | ASGI server for FastAPI |
| `spacy` | Semantic filtering of ethnobotanical records |
| `tqdm` | Progress reporting during import |
| `mkdocs` | Documentation generation |

### Domain-specific BioKB packages

The following packages are pulled directly from Git repositories:

- `biokb-chebi`
- `biokb-coconut`
- `biokb-ipni`
- `biokb-wcvp`
- `biokb-taxtree`

For the **full list of dependencies and versions**, please check the **pyproject.toml** file in the repository.