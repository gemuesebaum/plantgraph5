![plantgraph5](docs/imgs/logo_readme.png)

# PlantGraph5

**A knowledge-graph pipeline that links Mediterranean medicinal plants to their compounds, enzyme targets and biological processes, as groundwork for studying wound healing.**

![Python](https://img.shields.io/badge/python-3.12-blue)
![Neo4j](https://img.shields.io/badge/Neo4j-5.26-018bff)
![MySQL](https://img.shields.io/badge/MySQL-8.4-4479a1)
![FastAPI](https://img.shields.io/badge/FastAPI-0.129-009688)
![RDF](https://img.shields.io/badge/RDF-Turtle-orange)

> A team project from the **Programming Lab 2** course (b-it / University of Bonn, winter term 2025/26).
> It is a data-integration pipeline. It does not identify drug candidates: it builds the data infrastructure that such an analysis would start from.
> The code is unchanged from what was handed in.

---

## Motivation

Chronic, non-healing wounds affect an estimated 2% of the world's population. For centuries, people around the Mediterranean have treated wounds with local medicinal plants. Ethnobotanical studies record *which* plants they used, but very few of those plants have been chemically characterised.

The goal of this project was to connect that traditional knowledge with biochemical databases, so that a question like *"which known compounds of this plant interact with which enzymes and biological processes?"* can be asked in one place.

To do this, PlantGraph5 merges seven databases (ethnobotanical, taxonomic, chemical, enzyme and Gene Ontology data) into a single **Neo4j knowledge graph**.

---

## What the graph contains

These numbers describe the graph and a test run on 20 plants. They are database lookups, not evidence of any wound-healing effect.

| | |
|---|---|
| Knowledge graph size | **~9.5 M nodes, ~22 M relationships** |
| Cross-database links (`SAME_AS`) | **> 1.7 M** |
| Test set: 20 Mediterranean plants most often cited for wound care in the literature | **20 / 20** found in the graph, each with a wound-related usage record |
| Unique secondary metabolites retrieved | **5,498** (18 of 20 plants) |
| Plant → compound → enzyme associations | **29,777** (15 plants) |
| Unique GO-term links (functional annotation) | **5,548** |

Coverage varies a lot between plants and between source databases: COCONUT, for example, has no compounds for *Malva neglecta*.

The methods, figures and discussion are in the **[project report](scientific_report.md)**.

---

## What was given vs. what we built

The course provided a starting point. The rest of the pipeline is our team's work.

**Provided by the course**

- The [`biokb`](https://github.com/biokb) libraries, which download ChEBI, COCONUT, IPNI, WCVP, NCBI Taxonomy and BRENDA into relational databases and export them as RDF/Turtle
- Pre-built Turtle archives for those databases, plus the ethnobotanical databases (EthnobotV1 and V2) as SQLite downloads
- A basic Turtle → Neo4j loader

**Added by our team**

| Area | What we built |
|---|---|
| **Ethnobotany → graph** | SQLAlchemy models for the EthnobotV1 and V2 databases. A filter that keeps only wound-relevant usage records, in two layers: regex keyword matching, then optional **spaCy embedding similarity**. Plant names mapped to NCBI Taxonomy IDs. Export of `TraditionalUsage` and `ImportanceStatistic` nodes as Turtle. |
| **Gene Ontology layer** | Parses the GO ontology (`pronto`). Attaches GO terms to the ChEBI cross-reference nodes already in the graph, plus every ancestor term (`HAS_GO_TERM`, `HAS_PARENT`). A compound can then be linked to broad processes such as inflammation or tissue repair. |
| **Data staging** | `DBManager` / `DBImporter`: download every source and stage it into a **MySQL** database running in a container |
| **Graph loading** | Extended Neo4j importer: batched loading of Turtle archives, a uniqueness constraint on `Resource.uri`, and clean re-imports |
| **REST API** | A **FastAPI** service with 32 endpoints to download, import and query each database (ChEBI, COCONUT, IPNI, TaxTree, WCVP, EthnobotV1/V2), protected by HTTP Basic auth |
| **Infrastructure** | A Podman/Docker Compose stack (MySQL, phpMyAdmin, Neo4j) configured through a `.env` file |
| **Analysis** | Example Cypher queries that follow plant → compound → enzyme / GO term, and the figures in the project report |
| **Quality & docs** | `pytest` tests (API and Turtle generation), 8 demo notebooks, an MkDocs site, the scientific report and a presentation |

---

## How it works

1. **Extract**: download the sources and stage them into MySQL with SQLAlchemy.
2. **Transform**: filter for wound relevance, harmonise identifiers (NCBI tax IDs, ChEBI IDs) and serialise everything as RDF triples with consistent URI namespaces.
3. **Load**: batch-import the Turtle files into Neo4j, with a uniqueness constraint on `Resource.uri` so that sources merge on shared identifiers.

**Tech stack:** Python 3.12 · SQLAlchemy · pandas · RDFLib · rdflib-neo4j · Neo4j · MySQL · spaCy · pronto · FastAPI · pytest · Podman Compose · uv · MkDocs

---

## Repository layout

```
src/plantgraph5/
├── db/                  # DBManager + DBImporter: download & stage sources into MySQL
├── ethnobot_v1/         # ORM models + wound-filtering + Turtle export for EthnobotV1
├── ethnobot_v2/         # ORM models for EthnobotV2 (article/table-level records)
├── go_terms/            # Gene Ontology → Turtle, attached to ChEBI xrefs
├── api/                 # FastAPI service
├── import_existing_ttl.py  # Neo4j Turtle importer
├── namespaces.py        # shared RDF namespaces
└── constants.py         # URLs, paths, connection strings
docs/notebooks/          # executable walkthroughs of every pipeline step
tests/                   # pytest suite
scientific_report.md     # full write-up with results
docker-compose.yml       # MySQL + phpMyAdmin + Neo4j
```

---

## Getting started

### Requirements

- Python 3.12
- Podman (or Docker) with Compose
- [uv](https://docs.astral.sh/uv/) (recommended)

### Install

```bash
git clone <this-repo-url>
cd plantgraph5

uv venv && source .venv/bin/activate
uv sync
# or, without uv:  python3 -m venv .venv && source .venv/bin/activate && pip install .
```

### Start the services

```bash
cp .env_template .env          # defaults work out of the box
podman-compose up --build -d   # MySQL, phpMyAdmin, Neo4j
```

| Service | URL / port | Default login |
|---|---|---|
| Neo4j Browser | http://localhost:7474 (Bolt `7687`) | `neo4j` / `neo4j_password` |
| phpMyAdmin | http://localhost:8081 | `pg5_user` / `pg5_password` |
| MySQL | `localhost:3306` | `pg5_user` / `pg5_password` |

> These are local development defaults for the course project and are not meant for deployment.
> If notebooks fail, start from a clean slate (remove containers and volumes) and run `podman-compose --env-file .env_template up -d`.

### Run the pipeline

The notebooks in [`docs/notebooks/`](docs/notebooks) walk through each step:

| Notebook | Purpose |
|---|---|
| `demo.ipynb` | End-to-end demo of the plant → compound → enzyme / GO queries, with figures |
| `importer_manager_demo.ipynb` | Download sources and stage them into MySQL |
| `biokb_create_ttls.ipynb` | Generate Turtle files from the biokb databases |
| `ethnobot_v1_ttls.ipynb` | Filter ethnobotanical records and export Turtle files |
| `go_terms_ttls.ipynb` | Build the Gene Ontology layer |
| `import_ttls_neo4j.ipynb` | Load all Turtle files into Neo4j |
| `cypher_queries.ipynb` | Example analytical Cypher queries |
| `biokb_query_examples.ipynb` | Query the relational biokb databases directly |

Example query: plants with a wound-related traditional usage.

```cypher
MATCH (p:Resource)-[:HAS_TRADITIONAL_USAGE]->(u:Resource)
RETURN p, u
LIMIT 25
```

### API (optional)

```bash
uvicorn plantgraph5.api.main:app --reload    # then open http://127.0.0.1:8000/docs
```

By default the API uses a local SQLite database. Set `CONNECTION_STR` (for example in `.env`) to use MySQL instead:

```bash
export CONNECTION_STR="mysql+pymysql://pg5_user:pg5_password@localhost:3306/plantgraph5"
```

### Tests

```bash
uv run pytest
```

The tests do not need the container stack running. If a `.env` file sets a MySQL `CONNECTION_STR`, MySQL must be running and populated. Remove the variable to fall back to SQLite.

---

## Limitations & outlook

- The graph links plants to compounds, enzymes and GO terms. It does **not** rank or validate drug candidates, and no link in it is evidence of a wound-healing effect.
- Any candidate taken from the graph would still need proper analysis and experimental validation.
- Coverage depends on the source databases. Compounds without ChEBI cross-references drop out of the enzyme and GO analyses.
- EthnobotV1 stores one aggregated usage record per species. Integrating EthnobotV2 into the graph would give article-level evidence.
- Possible extensions: add ChEMBL and DrugBank to widen the drug-target space, run a GO enrichment analysis on wound-healing gene sets, and add the reverse *disease-to-drug* workflow.

---

## Data sources

| Source | Content |
|---|---|
| [COCONUT](https://coconut.naturalproducts.net) | Natural-product compounds & their source organisms |
| [ChEBI](https://www.ebi.ac.uk/chebi) | Chemical entities & ontology |
| [BRENDA](https://www.brenda-enzymes.org) | Enzymes, inhibitors & activators |
| [NCBI Taxonomy](https://www.ncbi.nlm.nih.gov/taxonomy) | Taxonomic identifiers |
| [Gene Ontology](https://geneontology.org) | Biological-process annotations |
| [IPNI](https://www.ipni.org) | Plant name identifiers |
| [WCVP](https://wcvp.science.kew.org) | Accepted plant names & distribution |
| EthnobotV1 / V2 | Traditional medicinal-use records (provided by the course) |

---

## Team

All members contributed equally.

| Member | Role |
|---|---|
| Arianna Zuanazzi | Software developer: data integration (Manager/Importer, MySQL staging) |
| **Paul Korte** | Data engineer: knowledge graph (EthnobotV1 & Gene Ontology layers, Turtle generation, Neo4j import) |
| Nuriye Solcan Teknekaya | Software developer: demo notebooks, testing & validation |
| Maryam Mounad | Documentation & communications lead (scientific report, README) |
| David Buchmann | Software developer: backend & testing (FastAPI, pytest) |

## License

MIT
