from neo4j import Driver, GraphDatabase
import plantgraph5.constants as c
import urllib.request
from pronto import Ontology
from pronto import Term
import plantgraph5.namespaces as namespaces
from rdflib import RDF, XSD, Literal, URIRef, Graph
from pathlib import Path
import re
from typing import Iterable
import requests

"""
The Rational behind this class is to ad gene ontology terms to the knowledge graph. In the knowledge graph we notices
reference nodes to gene ontology that where attached to compounds. Our Idea was simple, we add the corresponding go
terms to the xref nodes and add all go terms further up the hierarchy with the hope to find a connection to a go term
that is somehow related to wound healing, inflammation, or similar concepts
To keep the structure of the knowledge graph simple and maintain easy usage we attached go term nodes to the xref nodes
via HAS_GO_TERM relationship and then added all go terms
further up the hierarchy via HAS_PARENT relationship. The exact relationships between go terms are irrelevant in our use case
specific use case. 
"""


class TurtleCreatorGO:
    
    def __init__(self,
                 uri: str = c.URI_NEO4J,
                 auth: Iterable[str] = c.AUTH_NEO4J,
                 export_to_folder: str|Path = c.PATH_TURTLES_FOLDER,
                 go_url: str = c.GO_URL,
                 path_go_file: str|Path = c.PATH_GO_FILE,
                 wound_related_keywords: Iterable[str] = c.WOUND_RELATED_KEYWORDS_FOR_REGEX,
                 verbose: bool = True) -> None:

        self.uri: str = uri
        self.auth: Iterable[str] = auth
        self.driver: Driver = GraphDatabase.driver(uri, auth=self.auth)
        
        self.go_url: str = go_url
        self.path_go_file: Path = Path(path_go_file)
        self.export_to_folder = Path(export_to_folder)
        self._go = None
        
        self.verbose = verbose
        
        # These are used to clearly flag go term nodes that
        # are directly related to the keywords skin or wound 
        # This way we do not necessarily have to perform string searches
        # when querying the knowledge graph. Rather we can simply
        # query for a go node that has the property of matching to
        # either of the keywords
        self.pattern_skin  = re.compile(r"\bskin\b", re.IGNORECASE)
        self.pattern_wound = re.compile(r"\bwound\b", re.IGNORECASE)

        self.wound_related_keywords: Iterable[str] = wound_related_keywords

        self.pattern_wound_related = re.compile(
            pattern=r"\b(" + "|".join(map(re.escape, self.wound_related_keywords)) + r")\b",
            flags=re.IGNORECASE
        )

        
    # Retrieves the gene Ontology     
    @property    
    def go(self) -> Ontology:
        
        if self._go is None:
            if not self.path_go_file.exists():
                try:
                    self._print("Downloading GO ontology...")
                    urllib.request.urlretrieve(url=self.go_url, filename=self.path_go_file)
                    self._print(f"Download finished!")
                except Exception:
                    self._print("Urllib request failed. Attempting to download via requests library")
                    response = requests.get(self.go_url, headers={"User-Agent": "Mozilla/5.0"})
                    with open(self.path_go_file, "wb") as f:
                        f.write(response.content)
                    self._print(f"Download finished!")
            self._go = Ontology(str(self.path_go_file))

        return self._go
    
    def _print(self, text:str) -> None:
        """Creates console outputs depending on verbose flag of the class

        Parameters
        ----------
        text : str
            Any string type object
        """
        if self.verbose:
            print(text)
        
    def _get_go_identifiers(self) -> list[str]:
        """Queries for gene ontology references in the knowledge graph
        and returns a list of gene ontology identifiers

        Returns:
            Graph: rdf graph instance
        """
        
        with self.driver.session() as session:
            
            query = """
            MATCH (n:XrefGo) RETURN n.uri AS uri
            """
            result = session.run(query)
            go_references = [r["uri"].split("/")[-1] for r in result]
            return go_references
        
    
    def _get_empty_graph_with_namespaces(self) -> Graph:
        """Create and return an empty RDF graph

        Returns:
            Graph: rdf graph instance
        """

        graph = Graph()

        graph.bind(prefix="relation", namespace=namespaces.go_relation)
        graph.bind(prefix="node", namespace=namespaces.go_node)
        graph.bind(prefix="go_term", namespace=namespaces.go_term_ns)
        graph.bind(prefix="xs", namespace=XSD)
        graph.bind(prefix="go_xref", namespace=namespaces.go_xref)

        return graph
    
    def create_turtle_files(self, filter_obsolete: bool = True) -> None | Path:
        """Central function to create turtle files for go terms.
        It retrieves the go terms that are referenced in XrefGo nodes
        in the knowledge graph
        Using the retrieved Go terms, RDF triples are recursively built
        for the retrieved go terms and all go terms that are higher up in
        the ontology.
        
        File is written to the defined output directory

        Returns
        -------
        None | Path
            Path to the created turtle file or None if no go terms were retrieved.
        """
        
        graph: Graph = self._get_empty_graph_with_namespaces()
        
        go_terms: set[str] = set(self._get_go_identifiers())
        
        if not go_terms:
            self._print("No GO terms found in the knowledge graph. No TTL file will be created.\n"
                             "Turtle files will only be created based on nodes with label (n:XrefGo).\n"
                             "Check whether Neo4j is up and running and whether there are XrefGo nodes in the graph.")
            return
        
        visited: set = set()
        GO_ROOTS: set[str] = {"GO:0008150", "GO:0003674", "GO:0005575"}
    
        self._print("Creating turtle file for GoTerm nodes...")
        for go_term in go_terms:
            
            self._add_go_to_graph_rec(go_term=go_term,
                                      graph=graph,
                                      visited=visited,
                                      go_terms=go_terms,
                                      go_roots=GO_ROOTS,
                                      filter_obsolete=filter_obsolete)
            
        if len(graph) > 0:
            out_destination: Path = (self.export_to_folder / "go_term.ttl")
            graph.serialize(destination=out_destination, format="ttl")
            self._print(f"Done. File created at: {str(out_destination)}")
            return out_destination
        else:
            self._print("Warning: No valid GO term identified for turtle file creation. No file created. Returning None...")
            return
    
    def create_turtle_from_go_list(self, go_list: Iterable[str], filter_obsolete: bool = True) -> None | Path:
        """Central function to create turtle files for go terms.
        RDF triples are recursively built based on the list provided
        for the retrieved go terms and all go terms that are higher up in
        the ontology.
        
        File is written to the defined output directory

        Parameters
        ----------
        go_list : Iterable[str]
            List of go term identifiers

        Returns
        -------
        None | Path
            Path to the created turtle file or None if no go terms were retrieved.
        """
        go_terms: set[str] = set(go_list)
        
        if not go_terms:
            self._print("No GO terms provided. No TTL file will be created.")
            return
        
        graph: Graph = self._get_empty_graph_with_namespaces()
        visited: set = set()
        GO_ROOTS: set[str] = {"GO:0008150", "GO:0003674", "GO:0005575"}

        self._print("Creating turtle file for provided GO terms...")
        for go_term in go_terms:
            self._add_go_to_graph_rec(go_term=go_term,
                                      graph=graph,
                                      visited=visited,
                                      go_terms=go_terms,
                                      go_roots=GO_ROOTS,
                                      filter_obsolete=filter_obsolete)
        
        if len(graph) > 0:
            out_destination: Path = (self.export_to_folder / "go_term.ttl")
            graph.serialize(destination=out_destination, format="ttl")
            self._print(f"Done. File created at: {str(out_destination)}")
            return out_destination
        else:
            self._print("Warning: No valid GO term identified for turtle file creation. No file created. Returning None...")
            return
    
    
    def create_turtle_for_all_go(self, filter_obsolete: bool =True) -> Path:
        """Central function to create turtle files for go terms.
        RDF triples are recursively built for the complete gene
        ontology (GO)

        Returns
        -------
        Path
            Path to the created turtle file
        """
        graph: Graph = self._get_empty_graph_with_namespaces()
        visited: set = set()
        GO_ROOTS: set[str] = {"GO:0008150", "GO:0003674", "GO:0005575"}

        all_go_ids: list = list(self.go)
        
        self._print("Creating turtle file for all GO terms...")
        for go_term in all_go_ids:
            self._add_go_to_graph_rec(go_term=go_term,
                                    graph=graph,
                                    visited=visited,
                                    go_terms=set(all_go_ids),
                                    go_roots=GO_ROOTS,
                                    filter_obsolete=filter_obsolete)

        out_destination = self.export_to_folder / "go_term_all.ttl"
        graph.serialize(destination=out_destination, format="ttl")
        self._print(f"Done. Turtle file created containing the complete Gene Ontology. File created at: {out_destination}")
        return out_destination

    
    def _add_go_to_graph_rec(self, go_term:str,
                             graph: Graph,
                             visited: set,
                             go_terms:set, 
                             go_roots:set,
                             filter_obsolete: bool) -> None:
        """Recursive function that traverses up the gene ontology(GO)
        until it reaches one of the root nodes. Thereby not only the
        go terms referenced in the knowledge graph are included, but also
        go terms that are related to the downstream term.

        Args:
            go_term (str): the name of the go term
            graph (Graph): rdf graph instance
            visited (set): tracks all already visited go terms
            go_terms (set): go term buffer that have to be traversed recursively
            go_roots (set): the gene ontology roots
        """

        if go_term in visited:
            return
        
        visited.add(go_term)
        
        go_term_node: URIRef = namespaces.go_term_ns[go_term]
        go_ref_node: URIRef = namespaces.go_xref[go_term]
        try:
            term = self.go[go_term]
        except KeyError: 
            self._print(f"WARNING: GO term {go_term} not found in GO ontology, skipping.")
            return
        
        if not isinstance(term, Term) or (filter_obsolete and term.obsolete):
            self._print(f"Skipping {go_term}: Not a valid/active Term.")
            return
        
        name: str = term.name
        definition = str(term.definition)
        text: list[str] = [name,definition]
        
        contains_keyword_skin: bool = any(self.pattern_skin.search(s) for s in text)
        contains_keyword_wound: bool = any(self.pattern_wound.search(s) for s in text)
        contains_wound_related_keyword: bool = any(self.pattern_wound_related.search(s) for s in text)
        graph.add(
            triple=(
                go_term_node,
                RDF.type,
                namespaces.go_node["GoTerm"]
            )
        )
        
        graph.add(
            triple=(
                go_term_node,
                namespaces.go_relation["name"],
                Literal(name ,datatype=XSD.string)
            )
        )

        graph.add(
            triple=(
                go_term_node,
                namespaces.go_relation["definition"],
                Literal(definition,datatype=XSD.string)
            )
        )
        
     
        graph.add(
            triple=(
                go_term_node,
                namespaces.go_relation["matched_skin_keyword"],
                Literal(contains_keyword_skin,datatype=XSD.boolean)
            )
        )
        
   
        graph.add(
            triple=(
                go_term_node,
                namespaces.go_relation["matched_wound_keyword"],
                Literal(contains_keyword_wound,datatype=XSD.boolean)
            )
        )
 
        graph.add(
            triple=(
                go_term_node,
                namespaces.go_relation["matched_wound_related_keyword"],
                Literal(contains_wound_related_keyword,datatype=XSD.boolean)
                )
        )
            
        
        if go_term in go_terms:
            graph.add(
                triple=(
                    go_ref_node,
                    namespaces.go_relation["HAS_GO_TERM"],
                    go_term_node
                )
            )
        
        if go_term not in go_roots:
        
            
            parents: list = list(term.superclasses(1, with_self=False))

            for parent in parents:
                
                go_term_parent_node: URIRef = namespaces.go_term_ns[parent.id]
                
                graph.add(
                    triple=(
                        go_term_node,
                        namespaces.go_relation["HAS_PARENT"],
                        go_term_parent_node
                )
            )
                
            for parent in parents:
                
                self._add_go_to_graph_rec(go_term=parent.id,
                                          graph=graph,
                                          visited=visited,
                                          go_terms=go_terms,
                                          go_roots=go_roots,
                                          filter_obsolete=filter_obsolete)

            

        
        
        
        
        