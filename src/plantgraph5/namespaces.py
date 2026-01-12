"""RDF namespace URIs."""

from rdflib import Namespace

BASE_URI = "https://biokb.scai.fraunhofer.de"
BASE_URI_ETHNOBOT_V2 = f"{BASE_URI}/ethnobot_v1"
BASE_URI_GO = f"{BASE_URI}/GO"



ethnobot_traditional_usage_ns = Namespace(f"{BASE_URI_ETHNOBOT_V2}/traditional_usage#")
ethnobot_importance_statistic_ns = Namespace(f"{BASE_URI_ETHNOBOT_V2}/importance_statistic#")

ethnobot_relation = Namespace(f"{BASE_URI_ETHNOBOT_V2}/relation#")
ethnobot_node = Namespace(f"{BASE_URI_ETHNOBOT_V2}/node#")
tax_ns = Namespace("http://purl.obolibrary.org/obo/NCBITaxon_")




go_term_ns = Namespace(f"{BASE_URI_GO}/go_term#")
go_relation = Namespace(f"{BASE_URI_GO}/relation#")
go_node = Namespace(f"{BASE_URI_GO}/node#")

go_xref = Namespace("https://amigo.geneontology.org/amigo/term/")