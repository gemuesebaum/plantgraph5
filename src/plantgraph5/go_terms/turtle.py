"""
Function for converting the reactome data (in form of a .sql file) into an sqllite/mysql db that is queryable via sqlalchemy
"""


from neo4j import GraphDatabase
import plantgraph5.constants as c
import urllib.request
from pronto import Ontology
import plantgraph5.namespaces as namespaces
from rdflib import RDF, XSD, Literal, URIRef, Graph
from pathlib import Path
import re



class TurtleCreatorGO:
    
    def __init__(self,
                 uri = c.URI_NEO4J,
                 auth = c.AUTH_NEO4J,
                 export_to_folder = c.PATH_TURTLES_FOLDER,
                 go_url = c.GO_URL,
                 path_go_file = c.PATH_GO_FILE,
                 wound_related_keywords = c.WOUND_RELATED_KEYWORRDS_FOR_REGEX):

        self.uri = uri
        self.auth = auth
        self.driver = GraphDatabase.driver(uri, auth=self.auth)
        
        self.go_url = go_url
        self.path_go_file = path_go_file
        self.export_to_folder = Path(export_to_folder)
        self._go = None
        
        
        self.pattern_skin = re.compile(r"\bskin\b", re.IGNORECASE)
        self.pattern_wound = re.compile(r"\bwound\b", re.IGNORECASE)

        self.wound_related_keywords = wound_related_keywords

        self.pattern_wound_related = re.compile(
            r"\b(" + "|".join(map(re.escape, self.wound_related_keywords)) + r")\b",
            re.IGNORECASE
        )

        
        
    @property    
    def go(self):
        
        if self._go is None:
            if not self.path_go_file.exists():
                print("Downloading GO ontology...")
                urllib.request.urlretrieve(self.go_url, self.path_go_file)
                print(f"Download finished!")

            self._go = Ontology(self.path_go_file)

        return self._go
        
    def get_go_identifiers(self):
        
        with self.driver.session() as session:
            
            query = """
            MATCH (n:XrefGo) RETURN n.uri AS uri
            """
            result = session.run(query)

            go_references = [r["uri"].split("/")[-1] for r in result]
            return go_references
        
    
    def _get_empty_graph_with_namespaces(self) -> Graph:
        """Create and return an empty RDF graph."""

        graph = Graph()

        graph.bind(prefix="relation", namespace=namespaces.go_relation)
        graph.bind(prefix="node", namespace=namespaces.go_node)
        graph.bind(prefix="go_term", namespace=namespaces.go_term_ns)
        graph.bind(prefix="xs", namespace=XSD)
        graph.bind(prefix="go_xref", namespace=namespaces.go_xref)

        return graph
    
    def create_turtle_files(self):
        
        graph = self._get_empty_graph_with_namespaces()
        
        go_terms = set(self.get_go_identifiers())
        
        visited = set()
        GO_ROOTS = {"GO:0008150", "GO:0003674", "GO:0005575"}
    
    
        for go_term in go_terms:
            
            self._add_go_to_graph_rec(go_term, graph, visited, go_terms, go_roots=GO_ROOTS)
            
        out_destination = (self.export_to_folder / "go_term.ttl")
        graph.serialize(out_destination, "ttl")
        
        return out_destination

    
    def _add_go_to_graph_rec(self, go_term:str,
                             graph: Graph,
                             visited: set,
                             go_terms:set, 
                             go_roots:set):

        if go_term in visited:
            return
        
        visited.add(go_term)
        
        go_term_node: URIRef = namespaces.go_term_ns[go_term]
        go_ref_node = namespaces.go_xref[go_term]
        try:
            term = self.go[go_term]
        except KeyError: 
            print(f"WARNING: GO term {go_term} not found in GO ontology, skipping.")
            return
        
        name = term.name
        definition = str(term.definition)
        text = [name,definition]
        
        contains_keyword_skin = any(self.pattern_skin.search(s) for s in text)
        contains_keyword_wound = any(self.pattern_wound.search(s) for s in text)
        contains_wound_related_keyword = any(self.pattern_wound_related.search(s) for s in text)
        graph.add(
            (
                go_term_node, RDF.type, namespaces.go_node["GoTerm"]
            )
        )
        
        graph.add(
            (
                go_term_node, namespaces.go_relation["name"], Literal(name ,datatype=XSD.string)
            )
        )

        graph.add(
            (
                go_term_node, namespaces.go_relation["definition"], Literal(definition,datatype=XSD.string)
            )
        )
        
     
        graph.add(
        (
            go_term_node, namespaces.go_relation["matched_skin_keyword"], Literal(contains_keyword_skin,datatype=XSD.boolean)
            )
        )
        
   
        graph.add(
        (
            go_term_node, namespaces.go_relation["matched_wound_keyword"], Literal(contains_keyword_wound,datatype=XSD.boolean)
            )
        )
 
        graph.add(
        (
            go_term_node, namespaces.go_relation["matched_wound_related_keyword"], Literal(contains_wound_related_keyword,datatype=XSD.boolean)
            )
        )
            
        
        if go_term in go_terms:
            graph.add(
                (
                    go_ref_node, namespaces.go_relation["HAS_GO_TERM"], go_term_node
                )
            )
        
        if go_term not in go_roots:
        
            
            parents = term.superclasses(1, with_self=False)

            for parent in parents:
                
                go_term_parent_node: URIRef = namespaces.go_term_ns[parent.id]
                
                graph.add(
                (
                    go_term_node, namespaces.go_relation["HAS_PARENT"], go_term_parent_node
                )
            )
                
            for parent in parents:
                
                self._add_go_to_graph_rec(parent.id, graph, visited, go_terms, go_roots)

            

        
        
        
        
        