from plantgraph5.ethnobot_v1.models import TraditionalUsage, UsageType, Species, EBIndex ,plant_specimen_traditional_usage_association, PlantSpecimen
               
from rdflib import RDF, XSD, Literal, URIRef, Graph
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker

from pandas import DataFrame, Series
from tqdm import tqdm
import pandas as pd
import mapadaar.constants as c

import mapadaar.namespaces as namespaces
from pathlib import Path
import urllib.request
import zipfile
import spacy
import numpy as np
from numpy.typing import NDArray



class TurtleCreator:

    def __init__(
        self,
        engine: Engine | None = None,
        export_to_folder: str|Path = c.PATH_TURTLES_FOLDER,
        use_vector_embedding_search = True
    ):
        if not engine:
            if not c.PATH_ETHNOBOT_V1_DB.exists():
                urllib.request.urlretrieve(url=c.ETHNOBOT_V1_URL, filename=c.PATH_ETHNOBOT_V1_DB)
            engine = create_engine(f"sqlite:///{c.PATH_ETHNOBOT_V1_DB}")
        self.engine = engine
        self.export_to_folder = Path(export_to_folder)
        self.Session = sessionmaker(bind=self.engine)
        
        self.nlp = spacy.load("en_core_web_md")
        self.use_vector_embedding_search = use_vector_embedding_search
        self._df_traditional_usage = None
        self._ncbi_tax_id_table = None
        
    @property
    def df_traditional_usage(self) -> DataFrame:
        if self._df_traditional_usage is None:
            self._df_traditional_usage = self._get_df_traditional_usage()
        
        return self._df_traditional_usage
            
    @property
    def ncbi_tax_id_table(self):
        if self._ncbi_tax_id_table is None:
            self._ncbi_tax_id_table = self._get_ncbi_tax_id_table()
            
        return self._ncbi_tax_id_table

    def create_traditional_usage_ttl(self) -> Path:
        graph = self._get_empty_graph_with_namespaces()
        
        df: DataFrame = self._df_traditional_usage
        
        #print(df.info())
        # The idea is that we create per taxon node one traditional_usage node that
        # contains information about the ethnobotanical usage of the plant
        
        tax_ids = df["tax_id"].unique()
        
        
        
        print("Number of tax ids", len(tax_ids))
        
        for tax_id in tax_ids:
            
            # We extract from the large dataframe only the entries corresponding to the tax_id
            # that we are currently processing
            df_sub = df[df["tax_id"] == tax_id]
            
            # We take all unique usage terms connected to the tax id
            usage_terms = df_sub["usage_term"].unique()
            
            # We flag if in any of those entries the words skin and wound 
            # are explicitly used or associated 
            has_keyword_skin = df_sub["has_keyword_skin"].any()
            has_keyword_wound = df_sub["has_keyword_wound"].any()
            
            traditional_usage_node: URIRef = namespaces.ethnobot_traditional_usage_ns[str(tax_id)]
            
            graph.add(
                triple=(
                    traditional_usage_node,
                    RDF.type,
                    namespaces.ethnobot_node["TraditionalUsage"]
                )
            )
            graph.add(
                triple=(
                    traditional_usage_node,
                    RDF.type,
                    namespaces.ethnobot_node["DbEthnobotV1"]
                )
            )
            graph.add(
                triple=(
                    traditional_usage_node,
                    namespaces.ethnobot_relation["has_keyword_skin"],
                    Literal(has_keyword_skin, datatype=XSD.boolean)
                    )
                )
            graph.add(
                triple=(
                    traditional_usage_node,
                    namespaces.ethnobot_relation["has_keyword_wound"],
                    Literal(has_keyword_wound, datatype=XSD.boolean))
                )
            
            for usage_term in usage_terms:
                graph.add(
                triple=(
                    traditional_usage_node,
                    namespaces.ethnobot_relation["usage_description"],
                    Literal(usage_term, datatype=XSD.string)
                    )
                )

            taxon_node = namespaces.tax_ns[str(tax_id)]
            
            graph.add(
                triple=(
                    taxon_node,
                    namespaces.ethnobot_relation["HAS_TRADITIONAL_USAGE"],
                    traditional_usage_node)
                )
            
        out_destination = (self.export_to_folder / "traditional_usage.ttl")
        graph.serialize(out_destination, format="ttl")
            
        return out_destination
    
    def create_importance_statistic_ttl(self):
        
        df: DataFrame = self.df_traditional_usage
        graph = self._get_empty_graph_with_namespaces()
        
        
        
        
        tax_ids = df["tax_id"].unique()
        
        
        for tax_id in tax_ids:
            
            df_sub: DataFrame = df[df["tax_id"] == tax_id]
            
            if (df_sub["use_reports"] > 0).any():
                total_use_reports = df_sub["use_reports"].sum()
            else:
                total_use_reports = 0
            
            
            use_values: Series[float] = df_sub["use_value"]
            if (use_values > 0).any():
                use_value = use_values.sum() / (use_values > 0).sum()
            else:
                use_value = 0.0
            
            importance_statistic_node: URIRef = namespaces.ethnobot_importance_statistic_ns[str(tax_id)]
            traditional_usage_node: URIRef = namespaces.ethnobot_traditional_usage_ns[str(tax_id)]
            
            graph.add(
                triple=(
                    importance_statistic_node,
                    RDF.type,
                    namespaces.ethnobot_node["ImportanceStatistic"]
                )
            )
            
            graph.add(
                triple=(
                    importance_statistic_node,
                    RDF.type,
                    namespaces.ethnobot_node["DbEthnobotV1"]
                )
            )
            
            graph.add(
                triple=(
                    importance_statistic_node,
                    namespaces.ethnobot_relation["total_use_reports"],
                    Literal(total_use_reports, datatype=XSD.float)
                )
            )
            
            graph.add(
                triple=(
                    importance_statistic_node,
                    namespaces.ethnobot_relation["use_value"],
                    Literal(use_value, datatype=XSD.float)
                )
            )
            
            graph.add(
                triple=(
                    traditional_usage_node,
                    namespaces.ethnobot_relation["HAS_IMPORTANCE_STATISTIC"],
                    importance_statistic_node
                )
            )
        
        out_destination = (self.export_to_folder / "importance_statistic.ttl")
        graph.serialize(out_destination, format="ttl")
        
        return out_destination
            
            
        
        
        
    
    def create_turtle_files(self, use_vector_embedding_search: bool|None = None) -> None:
        """Generate RDF Turtle files from the database."""
        
        if use_vector_embedding_search is not None and isinstance(use_vector_embedding_search, bool):
            self.use_vector_embedding_search: bool = use_vector_embedding_search
            
        path_importance_statistic_ttl = self.create_importance_statistic_ttl()
        path_traditional_usage_ttl = self.create_traditional_usage_ttl()
        
        return path_importance_statistic_ttl, path_traditional_usage_ttl

    def _get_empty_graph_with_namespaces(self) -> Graph:
        """Create and return an empty RDF graph."""

        graph = Graph()

        graph.bind(prefix="relation", namespace=namespaces.ethnobot_relation)
        graph.bind(prefix="importance_statistic", namespace=namespaces.ethnobot_importance_statistic_ns)
        graph.bind(prefix="tax", namespace=namespaces.tax_ns)
        graph.bind(prefix="node", namespace=namespaces.ethnobot_node)
        graph.bind(prefix="traditional_usage", namespace=namespaces.ethnobot_traditional_usage_ns)
        graph.bind(prefix="xs", namespace=XSD)

        return graph
    
    def _get_df_traditional_usage(self) -> DataFrame:
        df: DataFrame = self._extract_traditional_usage_data()
        df = self._filter_traditional_usage_data(df=df)
        df = self._map_name_ncbi_tax_id(df)
        return df
    
    
    def _extract_traditional_usage_data(self):
        with self.Session.begin() as session:
            result = (
                session.query(
                    TraditionalUsage.usage_term, TraditionalUsage.usage_category,
                    UsageType.usage_type, Species.scientific_name, Species.genus,
                    Species.species, EBIndex.use_reports, EBIndex.use_value
                    )
                .join(UsageType)
                .join(plant_specimen_traditional_usage_association)
                .join(PlantSpecimen)
                .join(EBIndex)
                .join(Species)
                .filter(TraditionalUsage.usage_type_id.in_([1,4]) )
                
                ).all()
        
        cols: list[str] = ["usage_term","usage_category","usage_type","scientific_name","genus","species","use_reports","use_value"]
        df = pd.DataFrame(result, columns=cols)

        df: DataFrame = df.drop_duplicates()
        # Drop empty rows
        df = df.dropna(subset=cols, axis=0, how="all")
        # Set all string entries to lower case for easier handling
        df = df.map(lambda x: x.lower() if isinstance(x, str) else x)

        return df
    
    def _filter_regex(self, df:DataFrame, columns: list[str], keywords: list[str] = ["skin", "wound"]) -> DataFrame:
        pattern = "|".join(keywords)
        # Each column defined in the columns argument is searched for the keywords. If it contains a keyword True else False
        mask = df[columns].apply(lambda x: x.str.contains(pattern, case=False, regex=True)).any(axis=1)
        df["regex_match"] = mask
        
        # Looks redundant, these queries are there to explicitly mark the columns that contain
        # the keywords "skin" or "wound" exactly
        # This allows us to include other terms that might be inconclusive
        # while clearly marking the plants that contain 
        mask_contains_skin: Series[bool] = df[columns].astype(str).apply(lambda x: x.str.contains("skin", case=False, regex=True)).any(axis=1)
        mask_contains_wound: Series[bool] = df[columns].astype(str).apply(lambda x: x.str.contains("wound", case=False, regex=True)).any(axis=1)
        df["has_keyword_skin"] = mask_contains_skin
        df["has_keyword_wound"] = mask_contains_wound
        

        return df
    
    def _filter_using_text_embeddings(self, df: DataFrame, keywords: list[str]):
        df_filtered = df[~df["regex_match"]].copy()

        # Using the "en_core_web_md" model from the spacy library, keywords are converted to vector embeddings
        
        # The keywords are simply passed through the model "en_core_web_md"
        keywords_result: list = [self.nlp(k)[0] for k in keywords]
        
        # From the return you only take the vector embeddings
        keyword_vectors: NDArray  = np.array([k.vector for k in keywords_result])
        
        # Checks whether any of the keywords cannot be mapped to a valid vector
        if np.any(np.all(keyword_vectors == 0, axis=1)):
            raise ValueError("One of the keywords passed has no valid embedding. Change your choices")
        
        print("Shape keyword vectors", keyword_vectors.shape)

        # Then you push all the usage terms through the model
        # In batches of 100 to speed up the embedding
        # Depending on CPU you can choose higher batch sizes
        usage_terms_results = list(self.nlp.pipe(df_filtered["usage_term"], batch_size=100))
        
        # Same as for the keywords from the return of the model we only need the vextor embeddings
        term_vectors: NDArray = np.array(
            [term.vector if term.has_vector else np.zeros_like(keyword_vectors[0]) for term in usage_terms_results]
        )

        print("Shape term vectors", term_vectors.shape)
    
    
        cos_sim_match = np.zeros(len(term_vectors), dtype=bool)
        
        # Mark vectors that are all zero because they would later cause a division by zero error
        valid_terms: NDArray = np.linalg.norm(term_vectors, axis=1) > 0
        
        # Compute cosine similarity only for valid terms
        if valid_terms.any():
            
            # Cosine similarity is computed, Formula: <x,y>/norm(x)*norm(y)
            
            dot_products = term_vectors[valid_terms] @ keyword_vectors.T  
            norms_terms: NDArray  = np.linalg.norm(term_vectors[valid_terms], axis=1, keepdims=True)
            norms_keywords: NDArray  = np.linalg.norm(keyword_vectors, axis=1)
            cos_sim = dot_products / (norms_terms * norms_keywords)  
            cos_sim_match[valid_terms] = (cos_sim > 0.9).any(axis=1)

        # Assign back to original df
        df["cosine_similarity_match"] = False
        df.loc[df_filtered.index, "cosine_similarity_match"] = cos_sim_match

        return df
    
    
    def _filter_traditional_usage_data(self, df: DataFrame):
        
        columns_to_search: list[str] = ["usage_term","usage_category"]
        
        keywords_for_vector_embedding: list[str] = ["wound", "skin", "inflammation", "heal"]
        
        df = self._filter_regex(df, columns=columns_to_search, keywords=["skin"])
        if self.use_vector_embedding_search:
            df = self._filter_using_text_embeddings(df, keywords=keywords_for_vector_embedding)
            # Keep only the rows that have a regex or cosine_similarity_match
            df = df[df["regex_match"] | df["cosine_similarity_match"]]
        else:
            df = df[df["regex_match"]]
        
        
        # After trying out the vector embedding filtering we
        # Noticed that some keywords unrelated to wound healing often matched with the embedding approach
        # We simply filter out the words we noticed and that are clearly wrong and of high frequency
        words_exclude = ["stomach", "throat", "abdominal"]
        pattern: str = "|".join(words_exclude)
        
        # Tries to match the pattern to any entry in column "usage_term" or "usage_category"
        # If there is any match then True else False
        mask: Series[bool] = df[["usage_term","usage_category"]].apply(lambda x: x.str.contains(pattern, case=False, regex=True)).any(axis=1)

        # We exclude the rows that where matched
        df = df[~mask]
        
        return df.copy()
    
    
    def _map_name_ncbi_tax_id(self, df:DataFrame):

        cols: list[str] = ["scientific_name","genus","species"]
        
        # Drop rows that have missing values in all three rows
        df = df.dropna(subset=cols, axis=0, how="all")
        
        mask_missing: Series[bool] = (
            df["scientific_name"].isna() &
            (df["genus"].isna() |
            df["species"].isna())
        )
        # Drop rows where scientific_name is missing and "genus" or "species" is missing
        df = df[~mask_missing]

        mask: Series[bool] = (
            df["scientific_name"].isna() &
            df["genus"].notna() &
            df["species"].notna()
        )

        # Produce scientific name if it is not present by combining "genus" and "species" entry
        df.loc[mask, "scientific_name"] = (
            df.loc[mask, "genus"].str.strip() + " " +
            df.loc[mask, "species"].str.strip()
        )
        
        # Final sanity check
        # If any NA are left the rows are dropped
        df = df.dropna(subset=["scientific_name"], axis=0)

        name_id_mapper = self.ncbi_tax_id_table
        df["tax_id"] = df["scientific_name"].map(name_id_mapper)
        
        
        df = df.dropna(subset=["tax_id"])
        df["tax_id"] = df["tax_id"].map(lambda x: int(x))
        
        return df

        
    def _get_ncbi_tax_id_table(self, data_dir=c.PATH_DATA_FOLDER) -> dict[str, int]:
        

        zip_file_path = Path(data_dir) / "taxdmp.zip"
        names_file_path = Path(data_dir) / "names.dmp"

    
        if not names_file_path.exists():
            
            urllib.request.urlretrieve(c.NCBI_TAXONOMY_URL, zip_file_path)

    
            with zipfile.ZipFile(zip_file_path, "r") as z:
                z.extract("names.dmp", data_dir)

        
        df: DataFrame = pd.read_csv(
            filepath_or_buffer=names_file_path,
            sep="|",
            usecols=[0, 1, 3],
            names=["tax_id", "name", "name_class"],
        )
   
        cols = ["name", "name_class"]
        df[cols] = df[cols].apply(lambda x: x.str.strip().str.lower())
        
        df = df[df["name_class"] == "scientific name"]

        sci_name_tax_id_mapper: dict[str, int] = dict(zip(df["name"], df["tax_id"]))
     
        return sci_name_tax_id_mapper
        

    