# PlantGraph5 RESTful API

## Overview
The PlantGraph API provides programmatic access to additional databases integrated into PlantGraph. These include:

- Gene Ontology (GO) terms  
- Ethnobotanical datasets (V1 and V2)  
- Multiple BioKB sub-databases (ChEBI, IPNI, Coconut, TaxTree, WCVP)  

The API is built with FastAPI and exposes REST endpoints for querying, importing, and validating database connections.

## Database Configuration
By default, the API connects to a local SQLite database.

### Default Locations
- **BioKB databases**  
  ```
  ~/.biokb/biokb.db
  ```

- **Ethnobot databases**  
  ```
  <library_root>/dbs/
  ```

### Using a Custom Database
To connect to a different database (e.g., MySQL), set the `CONNECTION_STR` environment variable to a valid SQLAlchemy connection string.

Example:

```python
CONNECTION_STR="mysql+pymysql://user:password@host:port/database"
```

## Health and Database Checks

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/` | GET | Check API health |
| `/biokb/check_databases` | GET | Check BioKB databases |
| `/ethnobot_v1/check_database` | GET | Check Ethnobot V1 database |
| `/ethnobot_v2/check_database` | GET | Check Ethnobot V2 database |

## BioKB Libraries
Each BioKB library provides:
- A connection check endpoint  
- A data import endpoint  
- One or more query endpoints  

### BioKB – ChEBI

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/biokb_chebi/` | GET | Check ChEBI connection |
| `/biokb_chebi/import/` | GET | Import ChEBI data |
| `/biokb_chebi/compounds/` | GET | Query ChEBI compounds |

### BioKB – IPNI

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/biokb_ipni/` | GET | Check IPNI connection |
| `/biokb_ipni/import/` | GET | Import IPNI data |
| `/biokb_ipni/plants/` | GET | Query IPNI plants |

### BioKB – Coconut

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/biokb_coconut/` | GET | Check Coconut connection |
| `/biokb_coconut/import/` | GET | Import Coconut data |
| `/biokb_coconut/compounds/` | GET | Query Coconut compounds |

### BioKB – TaxTree

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/biokb_taxtree/` | GET | Check TaxTree connection |
| `/biokb_taxtree/import/` | GET | Import TaxTree data |
| `/biokb_taxtree/taxons/` | GET | Query TaxTree taxons |

### BioKB – WCVP

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/biokb_wcvp/` | GET | Check WCVP connection |
| `/biokb_wcvp/import/` | GET | Import WCVP data |
| `/biokb_wcvp/plants/` | GET | Query WCVP plants |
| `/biokb_wcvp/plants_by_location` | GET | Query WCVP plants by location |

## Ethnobotanical Databases
Two versions of ethnobotanical data are supported: V1 and V2.

### Ethnobot V1

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/ethnobot_v1/download` | GET | Download Ethnobot V1 data |
| `/ethnobot_v1/import_to_mysql` | GET | Import Ethnobot V1 data into MySQL |
| `/ethnobot_v1/plants/traditional_usage` | GET | Retrieve traditional plant usage |

### Ethnobot V2

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/ethnobot_v2/download` | GET | Download Ethnobot V2 data |
| `/ethnobot_v2/import_to_mysql` | GET | Import Ethnobot V2 data into MySQL |
| `/ethnobot_v2/articles/` | GET | Search articles |
| `/ethnobot_v2/journals/` | GET | Search journals |
| `/ethnobot_v2/tables/` | GET | Search tables |
| `/ethnobot_v2/plants/` | GET | Search plants |
| `/ethnobot_v2/plants/with_tables_and_diseases/` | GET | Search plants with tables and diseases |
| `/ethnobot_v2/diseases/` | GET | Search diseases |
| `/ethnobot_v2/diseases/with_plants_and_articles/` | GET | Search diseases with plants and articles |

## Summary
The PlantGraph API enables:

- Validation of database connections  
- Importing external biological and ethnobotanical datasets  
- Querying structured biological knowledge  
- Searching plants, compounds, taxonomy data, articles, and diseases  