---
marp: true
theme: gaia
paginate: true
footer: Plantgraph5 - Programming Lab 2026
math: mathjax
class: invert
style: |
  img[alt~="center"] {
    display: block;
    margin: 0 auto;
  }
---

# Plantgraph 5

A group project by Maryam Mounad, Nuriye Solcan, Arianna Zuanazzi, Paul Korte and David Buchmann

![center width:300px](imgs/plantgraph_5_logo.png)

--- 

## The Topic

In this group project, we created a library for the following purposes:

- Integration of various databases in a database instance
  - Biokb libraries, EthnobotV1 & V2, GO Terms
- Creation of turtle files & Import to Neo4j
- Querying across the resulting Knowledge graph using Cypher
- Documentation & Report on findings
  - Especially related to wound healing in plants from mediterranean regions found through ethnobotany

---

## Further features
- An easy-to-use API to quickly interact with the library
- Extensive demo notebooks to show full functionality
- In-depth README, Scientific Report & mkdocs
- Tests using pytest that check if the code works
- Possibility for containerized usage via podman
- Customization through a simple `.env` file

---

## Contributions

All group members contributed equally. 
Rough division of tasks:

- Arianna Zuanazzi: Software Developer (Data Integration)
- Paul Korte: Data Engineer (Knowledge Graphs)
- Nuriye Solcan: Software Developer (Demos & Validation)
- Maryam Mounad: Documentation & Communications Lead
- David Buchmann: Software Developer (Backend & Testing)

---

## Contributions
##### Arianna Zuanazzi - Software Developer (Data Integration)

- Development of Manager & Importer class
  - Import of necessary data sources & files
- Including Demo notebook to show functionality

Commits: 26 + 2 on the initial repository

---

## Contributions
##### Paul Korte - Data Engineer (Knowledge Graphs)

- Extension of the knowledge graph
- Data from Ethnobot-v1 database -> traditional usage + importance
- Data from Gene Ontology -> functional annotations for compounds
- Turtle file creation and import to Neo4j

Commits: 30 + 13 on the initial repository

---

## Contributions
##### Nuriye Solcan: Software Developer (Demos & Validation)

- Creation of (Demo) Notebooks
- Testing & Validation of code
- Helped spot errors, bugs and oversights

Commits: 57

---

## Contributions
##### Maryam Mounad: Documentation & Communications Lead

- Writing the Scientific Report & README.md
- Technical communication between team members
- Code validation & demonstration via notebooks

Commits: 35

---

## Contributions
##### David Buchmann: Software Developer (Backend & Testing)

- API development that pools functionality
- Writing Tests -> Validation of Code
- Supervision & Communication of structure & errors

Commits: 65 + 6 on the initial repository

---

## Issue Board

No open issues left, 41 issues in total

![center width:800px](imgs/presentation_issue_board.png)

--- 

## Outlook

- Data workflow is fully integrated & functional
- Further data inclusion is possible & easily implemented
- Almost endless possibilities for Cypher/SQL queries
- Notebooks guide the user to teach them the possibilities
- Can be used to identify model drug candidates in plants from certain regions, for various use cases
- API ensures full interactivity while being as user friendly as possible
