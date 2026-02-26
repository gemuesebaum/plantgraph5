# What is Plant Graph 5 ?

This is a python library presenting a computational framework for identifying Mediterranean plant metabolites as potential drug candidates for wound healing. It integrates ethnobotanical, metabolomic, taxonomic, and biomedical data from multiple curated sources into a unified Neo4j knowledge graph, linking plants, their secondary metabolites, human protein targets, and wound healing pathways.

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

## Usage

The pipeline is executed by running the notebooks in **docs/notebooks**.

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
| ChEBI | Bioactive molecules | https://www.ebi.ac.uk/chebi |
| IPNI | Plant taxonomy | https://www.ipni.org |
| WCVP | Plant taxonomy | https://wcvp.science.kew.org |

---

## Authors
- Arianna Zuanazzi
- David Buchmann
- Maryam Mounad
- Nuriye Solcan Teknekaya
- Paul Korte
  


