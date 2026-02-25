# Plant Graph

## Abstract 

Wound healing is a complex biological process that involves multiple interconnected molecular pathways. The identification of new therapeutic agents to support this process remains a highly active area of research. Given the historical and ongoing significance of plants in medicine, as highlighted in ethnobotanical literature, we hypothesize that unidentified metabolites from Mediterranean plants may have therapeutic properties that can enhance wound healing processes. Until now, identifying these compounds has been challenging and has required time-consuming ethnobotanical fieldwork and pharmacological laboratory experiments. 

This project presents a computational, in-silico framework for the systematic identification and evaluation of Mediterranean plant metabolites as potential drug candidates in the context of wound healing. We use a plant-to-drug approach that combines findings from ethnobotanical studies with data from biochemical, disease, drug, and chemical–gene/protein interaction databases to identify these metabolites. We integrated ethnobotanical and metabolomic databases to identify secondary metabolites from Mediterranean medicinal plants and evaluate their activity on human protein targets and pathways associated with wound healing. Data were drawn from multiple curated databases, including COCONUT, PubChem, BRENDA, KEGG, DisGeNET, DrugBank, and ChEMBL, and integrated using relational database systems and network analysis tools.

By employing our in-silico approach, which integrates data from various sources and utilizes computational methods,  we aim to accelerate the identification process and establish a foundation for future experimental validation and drug development.


## Introduction

From a clinical perspective, wound healing is crucial because the skin acts as the primary mechanical barrier that preserves physiological balance and protects the body from pathogens, dehydration, and external factors (Boleti et al., 2025). A failure in the healing process can result in chronic, non-healing wounds that may lead to severe infections, amputations, or even death. Globally, chronic wounds affect an estimated 178 million people, roughly 2.1% of the world's population, and impose a significant economic burden, with annual management costs exceeding $25 billion (Mamun et al., 2024). There is therefore an urgent, unmet medical need for effective treatments, particularly as the global population ages and rates of obesity and diabetes continue to rise (Järbrink et al., 2016).

At the molecular level, wound healing is an intricately orchestrated biological process comprising four overlapping phases: hemostasis, inflammation, proliferation, and tissue remodeling (Shukla et al., 2019). This complex sequence is driven by a dynamic interplay of signaling molecules, including growth factors such as VEGF, PDGF, and FGF, which stimulate cell division, and cytokines, which coordinate the inflammatory response (Lebedeva et al., 2023). Key regulatory pathways, including TGF-β/Smad3, NF-κB, and HIF-α, serve as essential molecular switches controlling immune activation, collagen deposition, and vascular regeneration (Zhang et al., 2025). Post-translational mechanisms, including ubiquitination and matrix metalloproteinase activity, further contribute to this regulation by governing protein stability and the orderly maturation of the extracellular matrix throughout the healing process (Zhang et al., 2025).

For thousands of years, medicinal plants have provided the primary resource for human healing, with ancient manuscripts such as Dioscorides' "De Materia Medica" serving as essential precursors to modern pharmacopoeias (Tsioutsiou et al., 2022). In modern pharmacology, this traditional knowledge has evolved into evidence-based phytotherapy, identifying bioactive molecules capable of regulating critical signaling pathways to coordinate tissue repair (Tsioutsiou et al., 2017). Secondary metabolites, including flavonoids, alkaloids, and tannins, have demonstrated anti-inflammatory, antioxidant, and immunomodulatory properties that directly modulate these wound healing pathways, establishing plants as a rich and pharmacologically relevant source of therapeutic candidates (Esad et al., 2025).

Plants from the Mediterranean region merit particular attention due to their exceptional biodiversity and a deep ethnobotanical heritage in which plant-based wound care has been practiced and transmitted across generations for millennia (Tsioutsiou et al., 2022). In modern Mediterranean communities, particularly in rural and underserved areas, these traditional practices remain a vital parallel system of care, with knowledge of medicinal plants frequently transmitted through matrilineal generations to manage skin conditions (Costa & Serra, 2025). Despite this rich heritage, a significant gap persists: only a small proportion of Mediterranean medicinal plants have been chemically characterized, and only 12% of species traditionally used for skin healing are currently catalogued by the European Medicines Agency (Tsioutsiou et al., 2017). This disparity underscores the need for systematic, scalable approaches to bridge traditional knowledge with modern drug discovery.

The aim of this study was, therefore, to develop a computational framework integrating ethnobotanical, metabolomic, and biochemical databases to systematically identify Mediterranean plant metabolites as potential therapeutic agents in wound healing.

---
## Methods

PlantGraph5 implements an ETL (Extract, Transform, Load) integration pipeline. It stages heterogeneous biomedical and ethnobotanical data in a relational database (MySQL), exports harmonized entities/relations as RDF/Turtle, and loads the resulting triples into a Neo4j graph database for query-driven analysis. The software is implemented in Python (≥3.12) and packaged as the plantgraph5 project with dependencies specified in pyproject.toml file.

### 2.1 Software design and implementation

#### 2.1.1 System architecture

The system is deployed using Podman Compose via docker-compose.yml, which provisions three services: a MySQL instance (mysql:8.4.0) as the mandatory relational staging layer, phpMyAdmin (phpmyadmin:5.2.1) for database inspection, and Neo4j (neo4j:5.26.14) as the final knowledge graph store. Service ports are exposed for local use, with MySQL on port 3306, phpMyAdmin on port 8081, and Neo4j on ports 7474 (Browser) and 7687 (Bolt). Neo4j authentication is configured via the compose environment variable NEO4J_AUTH=neo4j/neo4j_password, and MySQL authentication via MYSQL_USER=pg5_user and MYSQL_PASSWORD=pg5_password. These default credentials are used for the purposes of this course project.

The architecture also includes a FastAPI (fastapi:0.129.0) for an easily accessible user interface. This Application Programming Interface has different endpoints relating to the multiple databases implemented within this project. It allows the download, import and querying of the different databases with the click of a single button and is the interface to easily get to know and use most of the library’s functionality.
​

#### 2.1.2 Implementation overview (modules and responsibilities)

PlantGraph5 separates its functionality into three main components: relational access and preprocessing, RDF/Turtle generation, and Neo4j import.
Relational access and preprocessing are implemented using SQLAlchemy (sqlalchemy) to query and join tables from ethnobotanical and biomedical sources, supporting reproducible extraction of structured records. RDF/Turtle generation is implemented with RDFLib (rdflib) to serialize domain entities as RDF triples in Turtle format, with namespace handling centralized to ensure consistent URIs across datasets. Neo4j loading is implemented using the Neo4j Python driver (neo4j) in combination with the rdflib-neo4j backend (≥1.1) to parse Turtle triples into Neo4j as an RDF-style property graph. The main logic connecting these components is demonstrated in a series of example notebooks, which serve as executable documentation for each ETL step, including dataset import, Turtle export, and graph loading.

#### 2.1.3 Data flow (ETL stages)

The pipeline is organized into three sequential stages.
In Stage 1, data extraction and staging, selected curated datasets are imported into MySQL under the biokb database. The database is configured for UTF-8 encoding (utf8mb4) and persisted via a named volume (mysql:/var/lib/mysql) to support incremental development and re-runs without data loss.
In Stage 2, transformation to RDF/Turtle, the staged relational data is exported in a graph-compatible form as RDF/Turtle files. For ethnobotanical data, this transformation is handled by TurtleCreatorEthnobot, which serializes filtered plant usage records and writes the resulting Turtle files to a dedicated project directory.
In Stage 3, graph loading, the Turtle exports are loaded into Neo4j using Neo4jImporter (import_existing_ttl.py). The loader connects via Bolt (bolt://localhost:7687) and imports triples using rdflib_neo4j.Neo4jStore with batching enabled to improve performance. To prevent duplicate RDF resources across repeated imports, a uniqueness constraint on Resource.uri is created prior to loading if it does not already exist.

#### 2.1.4 Reproducibility and execution

The computational environment is fully specified in pyproject.toml, including core ETL libraries (sqlalchemy, pandas, rdflib, rdflib-neo4j, neo4j, tqdm, spacy) and domain-specific BioKB packages (biokb-chebi, biokb-coconut, biokb-ipni, biokb-wcvp, biokb-taxtree), which are pulled directly from Git repositories as uv sources to ensure consistent versioning for course reproduction. To reproduce the full pipeline, users start the Podman Compose stack to initialize the required services and persistent volumes and launch MySQL, phpMyAdmin, and Neo4j. Then execute the provided notebooks in sequence: first the import and Turtle export notebook, followed by the Neo4j loading notebook.

#### 2.1.5 Code quality and version control

The project is organized as a Python package (src/plantgraph5) with dedicated modules for database interactions, RDF/Turtle generation, and import utilities, improving readability and maintainability relative to monolithic notebooks. Notebooks are used for prototyping and for providing reproducible execution examples suitable for easy evaluation of package functions and capabilities. 

### 2.2 Data and analysis

#### 2.2.1 Input data sources and acquisition

The pipeline uses a mixture of downloadable database files (e.g., SQLite .db files and compressed archives) and publicly accessible biomedical resources. Source endpoints are represented in the codebase as constants (e.g., NCBI taxonomy dump URL, Gene Ontology URL, Coconut CSV URL, ethnobotanical database URL), enabling consistent data collection and clear tracking of data provenance.

#### 2.2.2 Ethnobotanical extraction and wound-related filtering

For ethnobotanical data, structured records are extracted from the ethnobot database using SQLAlchemy ORM models, joining traditional usage entries with specimen, species, and index statistics. Filtering is performed in two layers. First, a keyword-driven regex scan is performed over selected text fields (usage term/category). Second, an optional semantic filter applies SpaCy vector embeddings to retain descriptions semantically close to a wound-healing keyword set (cosine similarity threshold 0.9 in the current implementation). Records are then mapped to NCBI taxonomy IDs using a local mapping table derived from (names.dmp) in the NCBI taxonomy dump; this step creates a stable identifier bridge between ethnobotanical species names and other taxonomic resources in the graph.

#### 2.2.3 RDF/Turtle output semantics (graph integration contract)

PlantGraph5 represents extracted entities as RDF resources with stable URIs and typed nodes encoded via RDF type triples. Predicate namespaces are used to encode domain relations such as “taxon HAS_TRADITIONAL_USAGE” and computed attributes. This design supports merging across sources at the URI level when consistent identifiers are available, and it enables incremental loading into Neo4j while maintaining uniqueness via the Resource.uri constraint.

#### 2.2.4 Neo4j loading and validation (computational checks)

During import, the loader optionally clears a label scope prior to loading to allow clean re-imports. Each Turtle file within the ttls.zip archive is then parsed and loaded with progress reporting via tqdm. Import success is validated by successful completion of the notebook execution and by basic Neo4j sanity checks, including node and relationship counts and label distribution, performed via Cypher queries in the Neo4j Browser.



## Results & Discussion

## Conclusion

## References