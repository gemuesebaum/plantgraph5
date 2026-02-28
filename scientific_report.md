# Plant Graph

## Abstract 

Wound healing is a complex biological process that involves multiple interconnected molecular pathways. The identification of new therapeutic agents to support this process remains a highly active area of research. Given the historical and ongoing significance of plants in medicine, as highlighted in ethnobotanical literature, we hypothesize that unidentified metabolites from Mediterranean plants may have therapeutic properties that can enhance wound healing processes. Until now, identifying these compounds has been challenging and has required time-consuming ethnobotanical fieldwork and pharmacological laboratory experiments. 

This project presents a computational, in-silico framework for the systematic identification and evaluation of Mediterranean plant metabolites as potential drug candidates in the context of wound healing. We use a plant-to-drug approach that combines findings from ethnobotanical studies with data from biochemical, disease, drug, and chemical–gene/protein interaction databases to identify these metabolites. We integrated ethnobotanical and metabolomic databases to identify secondary metabolites from Mediterranean medicinal plants and evaluate their activity on human protein targets and pathways associated with wound healing. Data were drawn from multiple curated databases, including COCONUT, PubChem, BRENDA, KEGG, DisGeNET, DrugBank, and ChEMBL, and integrated using relational database systems and network analysis tools.

By employing our in-silico approach, which integrates data from various sources and utilizes computational methods,  we aim to accelerate the identification process and establish a foundation for future experimental validation and drug development.

---


## 1. Introduction

From a clinical perspective, wound healing is crucial because the skin acts as the primary mechanical barrier that preserves physiological balance and protects the body from pathogens, dehydration, and external factors (Boleti et al., 2025). A failure in the healing process can result in chronic, non-healing wounds that may lead to severe infections, amputations, or even death. Globally, chronic wounds affect an estimated 178 million people, roughly 2.1% of the world's population, and impose a significant economic burden, with annual management costs exceeding $25 billion (Mamun et al., 2024). There is therefore an urgent, unmet medical need for effective treatments, particularly as the global population ages and rates of obesity and diabetes continue to rise (Järbrink et al., 2016).

At the molecular level, wound healing is an intricately orchestrated biological process comprising four overlapping phases: hemostasis, inflammation, proliferation, and tissue remodeling (Shukla et al., 2019). This complex sequence is driven by a dynamic interplay of signaling molecules, including growth factors such as VEGF, PDGF, and FGF, which stimulate cell division, and cytokines, which coordinate the inflammatory response (Lebedeva et al., 2023). Key regulatory pathways, including TGF-β/Smad3, NF-κB, and HIF-α, serve as essential molecular switches controlling immune activation, collagen deposition, and vascular regeneration (Zhang et al., 2025). Post-translational mechanisms, including ubiquitination and matrix metalloproteinase activity, further contribute to this regulation by governing protein stability and the orderly maturation of the extracellular matrix throughout the healing process (Zhang et al., 2025).

For thousands of years, medicinal plants have provided the primary resource for human healing, with ancient manuscripts such as Dioscorides' "De Materia Medica" serving as essential precursors to modern pharmacopoeias (Tsioutsiou et al., 2022). In modern pharmacology, this traditional knowledge has evolved into evidence-based phytotherapy, identifying bioactive molecules capable of regulating critical signaling pathways to coordinate tissue repair (Tsioutsiou et al., 2017). Secondary metabolites, including flavonoids, alkaloids, and tannins, have demonstrated anti-inflammatory, antioxidant, and immunomodulatory properties that directly modulate these wound healing pathways, establishing plants as a rich and pharmacologically relevant source of therapeutic candidates (Esad et al., 2025).

Plants from the Mediterranean region merit particular attention due to their exceptional biodiversity and a deep ethnobotanical heritage in which plant-based wound care has been practiced and transmitted across generations for millennia (Tsioutsiou et al., 2022). In modern Mediterranean communities, particularly in rural and underserved areas, these traditional practices remain a vital parallel system of care, with knowledge of medicinal plants frequently transmitted through matrilineal generations to manage skin conditions (Costa & Serra, 2025). Despite this rich heritage, a significant gap persists: only a small proportion of Mediterranean medicinal plants have been chemically characterized, and only 12% of species traditionally used for skin healing are currently catalogued by the European Medicines Agency (Tsioutsiou et al., 2017). This disparity underscores the need for systematic, scalable approaches to bridge traditional knowledge with modern drug discovery.

The aim of this study was, therefore, to develop a computational framework integrating ethnobotanical, metabolomic, and biochemical databases to systematically identify Mediterranean plant metabolites as potential therapeutic agents in wound healing.

---
## 2. Methods

PlantGraph5 implements an ETL (Extract, Transform, Load) integration pipeline. It stages heterogeneous biomedical and ethnobotanical data in a relational database `(MySQL)`, exports harmonized entities/relations as `RDF/Turtle`, and loads the resulting triples into a Neo4j graph database for query-driven analysis. The software is implemented in `Python (≥3.12)` and packaged as the plantgraph5 project with dependencies specified in pyproject.toml file.

### 2.1 Software design and implementation

#### 2.1.1 System architecture

The system is deployed using Podman Compose via `docker-compose.yml`, which provisions three services: a MySQL instance `(mysql:8.4.0)` as the mandatory relational staging layer, phpMyAdmin `(phpmyadmin:5.2.1)` for database inspection, and Neo4j `(neo4j:5.26.14)` as the final knowledge graph store. Service ports are exposed for local use, with MySQL on port `3306`, phpMyAdmin on port 8081, and Neo4j on ports `7474` (Browser) and `7687` (Bolt). Neo4j authentication is configured via the compose environment variable `NEO4J_AUTH=neo4j/neo4j_password`, and MySQL authentication via `MYSQL_USER=pg5_user` and `MYSQL_PASSWORD=pg5_password`. These default credentials are used for the purposes of this course project.

The architecture also includes a FastAPI `(fastapi:0.129.0)` for an easily accessible user interface. This Application Programming Interface has different endpoints relating to the multiple databases implemented within this project. It allows the download, import and querying of the different databases with the click of a single button and is the interface to easily get to know and use most of the library’s functionality.
​

#### 2.1.2 Implementation overview (modules and responsibilities)

PlantGraph5 separates its functionality into three main components: relational access and preprocessing, RDF/Turtle generation, and Neo4j import.
Relational access and preprocessing are implemented using SQLAlchemy `(sqlalchemy)` to query and join tables from ethnobotanical and biomedical sources, supporting reproducible extraction of structured records. RDF/Turtle generation is implemented with RDFLib `(rdflib)` to serialize domain entities as RDF triples in Turtle format, with namespace handling centralized to ensure consistent URIs across datasets. Neo4j loading is implemented using the Neo4j Python driver `(neo4j)` in combination with the `rdflib-neo4j backend (≥1.1)` to parse Turtle triples into Neo4j as an RDF-style property graph. The main logic connecting these components is demonstrated in a series of example notebooks, which serve as executable documentation for each ETL step, including dataset import, Turtle export, and graph loading.

#### 2.1.3 Data flow (ETL stages)

The pipeline is organized into three sequential stages.

In Stage 1, data extraction and staging, selected curated datasets are imported into MySQL under the biokb database. The database is configured for UTF-8 encoding `(utf8mb4)` and persisted via a named volume `(mysql:/var/lib/mysql)` to support incremental development and re-runs without data loss.

In Stage 2, transformation to RDF/Turtle, the staged relational data is exported in a graph-compatible form as RDF/Turtle files. For ethnobotanical data, this transformation is handled by `TurtleCreatorEthnobot`, which serializes filtered plant usage records and writes the resulting Turtle files to a dedicated project directory.

In Stage 3, graph loading, the Turtle exports are loaded into Neo4j using Neo4jImporter `(import_existing_ttl.py)`. The loader connects via Bolt `(bolt://localhost:7687)` and imports triples using `rdflib_neo4j.Neo4jStore` with batching enabled to improve performance. To prevent duplicate RDF resources across repeated imports, a uniqueness constraint on Resource.uri is created prior to loading if it does not already exist.

#### 2.1.4 Reproducibility and execution

The computational environment is fully specified in pyproject.toml, including core ETL libraries `(sqlalchemy, pandas, rdflib, rdflib-neo4j, neo4j, tqdm, spacy)` and domain-specific BioKB packages `(biokb-chebi, biokb-coconut, biokb-ipni, biokb-wcvp, biokb-taxtree)`, which are pulled directly from Git repositories as uv sources to ensure consistent versioning for course reproduction. To reproduce the full pipeline, users start the Podman Compose stack to initialize the required services and persistent volumes and launch MySQL, phpMyAdmin, and Neo4j. Then execute the provided notebooks in sequence: first the import and Turtle export notebook, followed by the Neo4j loading notebook.

#### 2.1.5 Code quality and version control

The project is organized as a Python package `(src/plantgraph5)` with dedicated modules for database interactions, RDF/Turtle generation, and import utilities, improving readability and maintainability relative to monolithic notebooks. Notebooks are used for prototyping and for providing reproducible execution examples suitable for easy evaluation of package functions and capabilities. 

### 2.2 Data and analysis

#### 2.2.1 Input data sources and acquisition

The pipeline uses a mixture of downloadable database files (e.g., SQLite .db files and compressed archives) and publicly accessible biomedical resources. Source endpoints are represented in the codebase as constants (e.g., NCBI taxonomy dump URL, Gene Ontology URL, Coconut CSV URL, ethnobotanical database URL), enabling consistent data collection and clear tracking of data provenance.

#### 2.2.2 Ethnobotanical extraction and wound-related filtering

For ethnobotanical data, structured records are extracted from the ethnobot database using SQLAlchemy ORM models, joining traditional usage entries with specimen, species, and index statistics. Filtering is performed in two layers.

First, a keyword-driven regex scan is performed over selected text fields (usage term/category). Second, an optional semantic filter applies SpaCy vector embeddings to retain descriptions semantically close to a wound-healing keyword set (cosine similarity threshold 0.9 in the current implementation). Records are then mapped to NCBI taxonomy IDs using a local mapping table derived from `(names.dmp)` in the NCBI taxonomy dump; this step creates a stable identifier bridge between ethnobotanical species names and other taxonomic resources in the graph.

#### 2.2.3 RDF/Turtle output semantics (graph integration contract)

PlantGraph5 represents extracted entities as RDF resources with stable URIs and typed nodes encoded via RDF type triples. Predicate namespaces are used to encode domain relations such as “taxon `HAS_TRADITIONAL_USAGE`” and computed attributes. This design supports merging across sources at the URI level when consistent identifiers are available, and it enables incremental loading into Neo4j while maintaining uniqueness via the Resource.uri constraint.

#### 2.2.4 Neo4j loading and validation (computational checks)

During import, the loader optionally clears a label scope prior to loading to allow clean re-imports. Each Turtle file within the `ttls.zip` archive is then parsed and loaded with progress reporting via `tqdm`. Import success is validated by successful completion of the notebook execution and by basic Neo4j sanity checks, including node and relationship counts and label distribution, performed via Cypher queries in the Neo4j Browser.

---

## 3. Results & Discussion

### 3.1 Knowledge Graph Construction and Database Integration

The PlantGraph5 pipeline successfully integrated heterogeneous biomedical and ethnobotanical data from seven curated databases into a unified Neo4j knowledge graph. The resulting graph contains over 9.5 million nodes and 22 million relationships, spanning taxonomic, chemical, enzymatic, ethnobotanical, and functional annotation data. Key node types include 270,000 taxonomic entities from the NCBI TaxTree, 135,000 compounds from COCONUT, 200,000 compounds from ChEBI, 240,000 compounds from BRENDA, 434,000 plant records from WCVP, and 1,196 traditional usage records from EthnobotV1. The graph's relational backbone is provided by over 1.7 million SAME_AS relationships that bridge entities across databases, enabling cross-database traversal as demonstrated throughout this workflow.

The modular ETL architecture, separating relational staging in MySQL, RDF/Turtle serialization, and Neo4j loading, ensures reproducibility and supports incremental extension with additional data sources. The Resource.uri uniqueness constraint enforces graph integrity across repeated imports, making the system suitable for ongoing development and expansion.


### 3.2 Demonstration: Plant-to-Drug Workflow on Mediterranean Wound Healing Plants

To demonstrate the capabilities of the PlantGraph5 framework, the plant-to-drug workflow was applied to the 20 most frequently cited Mediterranean plant species in the wound healing ethnobotanical literature, as identified by Tsioutsiou et al. (2022). This plant set was chosen as it represents well-documented species with strong ethnobotanical evidence. This provides a meaningful benchmark for evaluating what the knowledge graph can retrieve and link computationally.

All 20 species were successfully retrieved as Taxon nodes from the NCBI TaxTree database, confirming complete taxonomic coverage for this plant set. This result demonstrates the graph's ability to serve as a reliable starting point for plant-based queries, regardless of the source nomenclature used.

#### 3.2.1 Ethnobotanical Evidence for Wound Healing

All 20 plants returned at least one traditional usage record flagged with “`has_keyword_wound = true`” from EthnobotV1, confirming their relevance to wound healing within the graph. Usage records were categorised primarily under "injury, poisoning or certain other consequences of external causes" and "neoplasms", reflecting the ICD-based classification system used in EthnobotV1. Descriptions ranged from direct wound references such as "wounds", "wounds healing", and "wounds with pus" to skin-adjacent conditions including inflammation, scabies, and insect bites. Several records contained Greek-language descriptions, including επούλωση πληγών (wound healing) and τσιμπήματα (insect bites), reflecting the regional Mediterranean origin of the underlying ethnobotanical data.

This result demonstrates that the graph can successfully link taxonomic plant identifiers with ethnobotanical usage evidence, which is a critical first step in the plant-to-drug workflow. However, EthnobotV1 stores a single aggregated usage record per species, which limits the depth of ethnobotanical analysis. Future iterations would benefit from the integration of EthnobotV2, which provides article and table level resolution, enabling richer and more specific ethnobotanical queries.

#### 3.2.2 Secondary Metabolite Profiles

A total of 5498 unique secondary metabolites were retrieved across 18 of the 20 plants from the COCONUT database, with *Malva neglecta* returning no compounds due to absent COCONUT coverage (figure 1). This demonstrates the library's ability to automatically identify and flag gaps in database coverage, a key advantage of the integrated knowledge graph approach over single-database queries. *Vitis vinifera* exhibited the richest metabolite profile (958 compounds), followed by *Allium sativum*(472), *Achillea millefolium* (452), and *Hypericum perforatum* (438), consistent with their well-documented phytochemical diversity in the literature.


**Figure 1. Number of COCONUT secondary metabolites retrieved per plant species via
SAME_AS traversal from NCBI TaxTree Taxon nodes.**
![Figure 1 — COCONUT Compounds per Plant](docs/imgs/fig1.png)

---

The QED drug-likeness and NP-likeness analyses (figure 2) illustrate the framework's capacity to prioritise compounds for downstream pharmacological investigation. By highlighting physicochemical properties such as molecular weight, logP, topological polar surface area, and Lipinski rule of five compliance directly from the graph, PlantGraph5 enables initial computational evaluation of metabolite libraries without the need for external chemoinformatic tools.


**Figure 2. QED drug-likeness score vs. NP-likeness score for COCONUT compounds per plant
species. Each point represents one compound. Higher QED values indicate more drug-like
physicochemical properties; higher NP-likeness reflects structural characteristics typical
of natural products.**

![Figure 2 — QED vs NP-Likeness](docs/imgs/fig2.png)

---

#### 3.2.3 Enzyme Target Identification

With the integration of  ChEBI, we identified  29777 plant-compound-enzyme associations across 15 of the 18 plants with compound data (figure 3). This links COCONUT metabolites to BRENDA enzyme classes through shared ChEBI identifiers. This cross-database linkage, spanning three databases through SAME_AS relationships, demonstrates the core value of the knowledge graph architecture: it allows us to resolve relationships that would otherwise require multiple separate database queries and manual identifier mappings in a single graph traversal.

*Allium sativum* (1088 enzyme targets) and *Allium cepa* (992 enzyme targets) demonstrated the largest enzymatic interaction profiles. *Vitis vinifera* (923) and *Matricaria chamomilla* (791) also showed substantial enzyme coverage, reflecting their rich and well-characterised secondary metabolite profiles. 


**Figure 3. Number of unique BRENDA enzyme targets per plant species, identified via
ChEBI-mediated compound bridging.**

![Figure 3 — Enzyme Targets per Plant](docs/imgs/fig3.png)

---

Both inhibitory and activating compound interactions were captured (Figure 4), reflecting the different types of pharmacological effects of plant metabolites relevant to wound healing modulation.


**Figure 4. Inhibitor vs. activating compound interactions per plant species, showing the
split between enzyme inhibition (`HAS_INHIBITOR`) and enzyme activation
(`HAS_ACTIVATING_COMPOUND`) relationships retrieved from BRENDA.**

![Figure 4 — Inhibitor vs Activator Split](docs/imgs/fig4.png)

---
#### 3.2.4 Functional Annotation via GO Terms

GO term annotation via ChEBI `HAS_XREF` relationships yielded 5548 unique GO term links across the 18 plants, providing functional biological context for the identified metabolites. *Allium sativum* (1027 GO terms) and *Allium cepa*(739) were the most functionally annotated species, while six plants returned no GO annotations due to limited ChEBI cross-reference coverage for their compounds. This again illustrates the framework's ability to clearly identify database coverage limitations, which is important for future data integration efforts.

The GO term layer represents the functional annotation step of the plant-to-drug workflow, linking plant metabolites not just to enzyme targets but to the broader biological processes they participate in. While a full GO enrichment analysis is beyond the scope of this demonstration, the framework is designed to support such analyses as the graph is extended with additional annotation data.

#### 3.2.5 Framework Evaluation and Limitations

The demonstration conducted on this plant set validates the functionality of the PlantGraph5 plant-to-drug workflow. This process spans taxonomic plant lookup through ethnobotanical filtering, compound retrieval, enzyme target identification, and functional annotation. The framework successfully traversed five database layers in a single analytical pipeline, producing results that would otherwise require substantial manual bioinformatic effort.


**Figure 5. Summary heatmap of all plant-to-drug workflow metrics across the 20 plant
species. Values are normalised per column to allow cross-metric comparison. Raw values
are annotated inside each cell.**

![Figure 5 — Summary Heatmap](docs/imgs/fig5.png)

---


Several limitations should be acknowledged. First, COCONUT coverage is incomplete for some Mediterranean species; for instance, both Ficus carica and Malva neglecta returned no compounds. Additionally, the `SAME_AS` bridging approach depends on shared chemical identifiers, meaning compounds without ChEBI cross-references are excluded from enzyme and GO term analyses. Finally, all findings are computational predictions and require experimental validation through in vitro and in vivo pharmacological studies.
We recommend that future extensions of the framework incorporate ChEMBL and DrugBank to expand the enzyme and drug target space. Additionally, integrating EthnobotV2 would enhance the ethnobotanical evidence available. It may also be beneficial to apply GO term enrichment analysis focused on gene sets related to the wound healing pathway. Furthermore, implementing a complementary disease-to-drug workflow would provide a bidirectional computational approach to Mediterranean plant drug discovery related to wound healing.

---

## 4. Conclusion

This study presented PlantGraph5, a graph-based ETL framework that integrates seven biomedical and ethnobotanical databases into a unified Neo4j knowledge graph for the computational identification of Mediterranean plant metabolites as potential wound healing drug candidates. The plant-to-drug workflow, demonstrated on 20 ethnobotanically documented species, successfully traversed five database layers, including taxonomic identification, compound retrieval, enzyme target mapping, and functional GO term annotation, all in a single analytical pipeline.

The main contribution of this work is not just the findings related to this specific set of plants, but the framework itself. It presents a reproducible, modular, and extensible infrastructure that significantly reduces the time and effort needed for early-stage computational drug discovery using plant sources. As database coverage expands and the complementary disease-to-drug workflow is implemented, PlantGraph5 has the potential to become a comprehensive computational platform that connects traditional ethnobotanical knowledge with modern systems pharmacology. This could accelerate the process of developing plant-based drug candidates.

---

## References
- Ay, S. T., Oumlzalp, A., & Ay, L. (2023). Edible Medicinal Plants of Mediterranean Region and Consumer Behavior. Traditional Medicine, 4(3), 1–23.
Boleti, A. P. de A., Jacobowski, A. C., Frihling, B. E. F., Cruz, M. V., Santos, K. F. D. P., Migliolo, L., Andrade, L. R. M. de, & Macedo, M. L. R. (2025). Wound Healing: Molecular Mechanisms, Antimicrobial Peptides, and Emerging Technologies in Regenerative Medicine. Pharmaceuticals, 18(10). https://doi.org/10.3390/ph18101525

- Cocco, E., Maccioni, D., Sanjust, E., Falconieri, D., Farris, E., & Maxia, A. (2022). Ethnopharmacobotany and Diversity of Mediterranean Endemic Plants in Marmilla Subregion, Sardinia, Italy. Plants, 11(22), 3165. https://doi.org/10.3390/plants11223165
  
- Costa, D., & Serra, R. (2025). Herbal medicine in chronic wounds in Calabria region of Italy: An ethnographic study. Frontiers in Sociology, 10. https://doi.org/10.3389/fsoc.2025.1638784

- Degner, S. C., Papoutsis, A. J., & Romagnolo, D. F. (2009). Health Benefits of Traditional Culinary and Medicinal Mediterranean Plants. Complementary and Alternative Therapies and the Aging Population, 541–562. https://doi.org/10.1016/B978-0-12-374228-5.00026-3
  
- Esad, M., Dimov, I., Choneva, M., Popova, M., Kokova, V., Apostolova, E., & Bivolarska, A. (2025). Molecular Mechanisms of Wound Healing: The Role of Medicinal Plants. Life, 15(11). https://doi.org/10.3390/life15111748

- Gürdal, B., & Kültür, Ş. (2013). An ethnobotanical study of medicinal plants in Marmaris (Muğla, Turkey). Journal of Ethnopharmacology, 146(1), 113–126. https://doi.org/10.1016/j.jep.2012.12.012

- Järbrink, K., Ni, G., Sönnergren, H., Schmidtchen, A., Pang, C., Bajpai, R., & Car, J. (2016). Prevalence and incidence of chronic wounds and related complications: A protocol for a systematic review. Systematic Reviews, 5(1), 152. https://doi.org/10.1186/s13643-016-0329-y

- Lebedeva, S. A., Galenko-Yaroshevsky (Jr.), P. A., Samsonov, M. Y., Erlich, A. B., Zelenskaya, A. V., Margaryan, A. G., Materenchuk, M. Y., Arshinov, I. R., Zharov, Y. V., Shelemekh, O. V., Lomsadze, I. G., & Demura, T. A. (2023). Molecular mechanisms of wound healing: The role of zinc as an essential microelement. Research Results in Pharmacology, 9(1), 25–39. https://doi.org/10.18413/rrpharmacology.9.10003

- Mamun, A. A., Shao, C., Geng, P., Wang, S., & Xiao, J. (2024). Recent advances in molecular mechanisms of skin wound healing and its treatments. Frontiers in Immunology, 15. https://doi.org/10.3389/fimmu.2024.1395479

- Montinari, M. R., Minelli, S., & De Caterina, R. (2019). The first 3500 years of aspirin history from its roots – A concise summary. Vascular Pharmacology, 113, 1–8. https://doi.org/10.1016/j.vph.2018.10.008

- Mssillou, I., Bakour, M., Slighoua, M., Laaroussi, H., Saghrouchni, H., Ez-Zahra Amrati, F., Lyoussi, B., & Derwich, E. (2022). Investigation on wound healing effect of Mediterranean medicinal plants and some related phenolic compounds: A review. Journal of Ethnopharmacology, 298, 115663. https://doi.org/10.1016/j.jep.2022.115663

- Shukla, S. K., Sharma, A. K., Gupta, V., & Yashavarddhan, M. H. (2019). Pharmacological control of inflammation in wound healing. Journal of Tissue Viability, 28(4), 218–222. https://doi.org/10.1016/j.jtv.2019.09.002

- Trajkovska-Broach, A., & Trajkovska Petkoska, A. (2023). Mediterranean herbs, spices, and medicinal plants—Natural remedies and rich sources of bioactive compounds. JSFA Reports, 3(1), 4–12. https://doi.org/10.1002/jsf2.96

- Tsioutsiou, E. E., Amountzias, V., Vontzalidou, A., Dina, E., Stevanović, Z. D., Cheilari, A., & Aligiannis, N. (2022). Medicinal Plants Used Traditionally for Skin Related Problems in the South Balkan and East Mediterranean Region—A Review. Frontiers in Pharmacology, 13. https://doi.org/10.3389/fphar.2022.936047

- Tsioutsiou, E. E., Miraldi, E., Governa, P., Biagi, M., Giordani, P., & Cornara, L. (2017). Skin Wound Healing: From Mediterranean Ethnobotany to Evidence based Phytotherapy. ATHENS JOURNAL OF SCIENCES, 4(3), 199–212. https://doi.org/10.30958/ajs.4-3-2

- Wound Healing: A Cellular Perspective | Physiological Reviews | American Physiological Society. (n.d.). Retrieved February 21, 2026, from https://journals.physiology.org/doi/full/10.1152/physrev.00067.2017?utm
  
- Zhang, Q., Gu, R., Dai, Y., Chen, J., Ye, P., Zhu, H., He, W., & Nie, X. (2025). Molecular mechanisms of ubiquitination in wound healing. Biochemical Pharmacology, 231, 116670. https://doi.org/10.1016/j.bcp.2024.116670

---