# Plant_Graph
This is a python library presenting a computational framework for identifying Mediterranean plant metabolites as potential drug candidates for wound healing, using data integration from multiple biological databases.

## Background
Mediterranean plants have a long history of medicinal use documented in ethnobotanical literature, yet many of their bioactive secondary metabolites remain uncharacterized. PlantGraph5 provides a systematic, in-silico pipeline to identify and evaluate plant-derived metabolites as therapeutic agents in wound healing. It integrates ethnobotanical, metabolomic, taxonomic, and biomedical data from multiple curated sources into a unified relational and graph-based system, reducing reliance on time-consuming experimental screening and providing a foundation for future in vitro and in vivo validation.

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
- PlantGraph5 implements a three-stage ETL pipeline to integrate heterogeneous ethnobotanical and biomedical data into a unified knowledge graph. Input data — including ethnobotanical records, NCBI taxonomy dumps, Gene Ontology files, and metabolomic datasets from sources like COCONUT — is retrieved from an OwnCloud WebDAV share and public endpoints, then staged into a MySQL database (`biokb`) running inside a Podman Compose stack. The BioKB notebook-driven pipeline handles extraction and transformation: ethnobotanical entries are filtered for wound-healing relevance using keyword regex and SpaCy semantic similarity, mapped to NCBI taxonomy IDs, and serialized as RDF/Turtle files (`ttls.zip`) using RDFLib. These Turtle exports are then loaded into Neo4j via the `rdflib-neo4j` backend, with a `Resource.uri` uniqueness constraint enforced to prevent duplicates across incremental imports. The resulting **PlantGraph5** knowledge graph links Mediterranean plants, their secondary metabolites, human protein targets, and wound healing pathways, and is queryable via Cypher through the Neo4j Browser.
---

### Services (Podman Compose Stack)

| Service | Image | Port(s) | Credentials |
|---|---|---|---|
| MySQL | `mysql:8.4.0` | `3306` | `MYSQL_USER=biokb_user` / `MYSQL_PASSWORD=biokb_passwd` |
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

## Dependencies
Dependencies are managed via `pyproject.toml`. See the file for the full list of required packages.


## Data sources

| Source | Type | URL |
|---|---|---|
| COCONUT | Plant metabolites | https://coconut.naturalproducts.net |
| NCBI Taxonomy | Taxonomic identifiers | https://ftp.ncbi.nlm.nih.gov/pub/taxonomy |
| Gene Ontology (GO) | Biological processes | https://geneontology.org |
| Ethnobotanical DB | Traditional medicinal use records | (OwnCloud DAV share) |
| PubChem | Chemical structures & bioactivities | https://pubchem.ncbi.nlm.nih.gov |
| DrugBank | Drug targets & mechanisms | https://go.drugbank.com |
| ChEMBL | Bioactive molecules | https://www.ebi.ac.uk/chembl |
| DisGeNET | Disease-gene associations | https://www.disgenet.org |
| KEGG | Metabolic pathways | https://www.genome.jp/kegg |

---

## Authors
- Arianna Zuanazzi
- David Buchmann
- Maryam Mounad
- Nuriye Solcan Teknekaya
- Paul Korte


