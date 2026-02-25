# PlantGraph5 Overview

**PlantGraph5** is a Python library for analyzing Mediterranean plant metabolites and their potential role in wound healing. This site provides an overview of the library, the ETL pipeline, and how to use the resulting knowledge graph and optional API.

## What is PlantGraph5?

PlantGraph5 combines data from multiple sources including **ChEBI**, **COCONUT**, **IPNI**, **NCBITaxTree**, **WCVP**, **ethnobotanical records**, and **Gene Ontology terms** into a **Neo4j knowledge graph**. The graph connects:

- Mediterranean plants  
- Their secondary metabolites  
- Traditional uses  
- Functional annotations from GO terms  

This setup allows structured exploration of relationships between plants, compounds, traditional knowledge, and biological processes relevant for wound healing.  

If desired, users can **further populate the graph with their own data** or access it programmatically via the included **FastAPI endpoints**.


## Features

- **ETL Pipeline:** Extract → Transform → Load for structured MySQL storage  
- **Data Filtering:** Identify wound-healing relevant plant records  
- **RDF/Turtle Export:** Harmonized entities and relations  
- **Neo4j Knowledge Graph:** Load triples and query with Cypher  
- **Optional API:** FastAPI endpoints for GO terms and ethnobotanical data  

