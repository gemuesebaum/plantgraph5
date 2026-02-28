from plantgraph5.ethnobot_v1.models import TraditionalUsage, UsageType, Species, EBIndex ,plant_specimen_traditional_usage_association, PlantSpecimen
import plantgraph5.constants as c
import plantgraph5.namespaces as namespaces


from rdflib import RDF, XSD, Literal, URIRef, Graph
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker

from pandas import DataFrame, Series
from tqdm import tqdm
import pandas as pd
from pathlib import Path
import urllib.request
import zipfile
import spacy
import numpy as np
from numpy.typing import NDArray
from typing import Iterable
import requests



class TurtleCreatorEthnobot:

    def __init__(
        self,
        engine: Engine | None = None,
        export_to_folder: str|Path = c.PATH_TURTLES_FOLDER,
        url_ethnobot_v1: str = c.ETHNOBOT_V1_URL,
        path_ethnobot_v1_db: str|Path = c.PATH_ETHNOBOT_V1_DB,
        ncbi_taxonomy_url: str = c.NCBI_TAXONOMY_URL,
        path_data_folder: str|Path = c.PATH_DATA_FOLDER,
        key_words_regex: Iterable[str] = c.KEYWORDS_REGEX_ETHNOBOT_V1,
        use_vector_embedding_search: bool = True,
        verbose:bool = True,
        ) -> None:
        
        path_ethnobot_v1_db = Path(path_ethnobot_v1_db)
        
        
        # If no engine is passed, the ethnobot_v1_db is downloaded
        # and an sqlalchemy engine is initialized referencing this engine
        if engine is None:
            if not path_ethnobot_v1_db.exists():
                urllib.request.urlretrieve(url=url_ethnobot_v1, filename=path_ethnobot_v1_db)
            engine = create_engine(f"sqlite:///{path_ethnobot_v1_db}")
        self.verbose = verbose
        self.engine: Engine = engine
        self.export_to_folder = Path(export_to_folder)
        self.export_to_folder.mkdir(parents=True, exist_ok=True)
        self.path_data_folder = Path(path_data_folder)
        self.ncbi_taxonomy_url: str = ncbi_taxonomy_url
        self.key_words_regex: Iterable[str] = key_words_regex
        self.Session = sessionmaker(bind=self.engine)
        
        # Loads the natural language processing model(nlp)
        # that we use to create word embeddings in later functions
        try:
            self.nlp = spacy.load("en_core_web_md")
        except (OSError, ImportError):
            self.nlp = None
            use_vector_embedding_search = False
            self._print("Warning: spaCy model 'en_core_web_md' not found. Vector embedding search disabled.")
            
        self.use_vector_embedding_search = use_vector_embedding_search
        
        self._df_traditional_usage = None
        self._ncbi_tax_id_table = None
    
    
    @property
    def df_traditional_usage(self) -> DataFrame:
        if self._df_traditional_usage is None:
            self._df_traditional_usage = self._get_df_traditional_usage()
        
        return self._df_traditional_usage
            
    @property
    def ncbi_tax_id_table(self) -> dict[str, int]:
        if self._ncbi_tax_id_table is None:
            self._ncbi_tax_id_table = self._get_ncbi_tax_id_table()
            
        return self._ncbi_tax_id_table
    
    def _print(self, text:str) -> None:
        if self.verbose:
            print(text)

    def create_traditional_usage_ttl(self) -> Path:
        """This function creates a turtle file containing information
        about the traditional usage of a plant. Only those usages are
        included that somehow relate to wound healing

        Returns:
            Path: path to the created turtle file
        """
        
        graph = self._get_empty_graph_with_namespaces()
        
        df: DataFrame = self.df_traditional_usage
        
        
        # The idea is that we create per taxon node one traditional_usage node that
        # contains information about the ethnobotanical usage of the plant
        
        tax_ids = df["tax_id"].unique()
        
        
        self._print("Creating turtle file for TraditionalUsage nodes...")
        for tax_id in tax_ids:
            
            # We extract from the large dataframe only the entries corresponding to the tax_id
            # that we are currently processing
            df_sub: DataFrame = df[df["tax_id"] == tax_id]
            
            # We take all unique usage terms and usage categories connected to the tax id
            usage_terms: list[str] = df_sub["usage_term"].dropna().unique().tolist()
            usage_categories: list[str] = df_sub["usage_category"].dropna().unique().tolist()
            
            # We flag if in any of those entries the words skin or wound 
            # are explicitly used or associated 
            has_keyword_skin: bool = bool(df_sub["has_keyword_skin"].any())
            has_keyword_wound: bool = bool(df_sub["has_keyword_wound"].any())
            
            traditional_usage_node: URIRef = namespaces.ethnobot_traditional_usage_ns[str(tax_id)]
            
            graph.add(
                triple=(
                    traditional_usage_node,
                    RDF.type,
                    namespaces.ethnobot_node[c.LABEL_TRADITIONAL_USAGE]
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
                
            for usage_category in usage_categories:
                graph.add(
                triple=(
                    traditional_usage_node,
                    namespaces.ethnobot_relation["usage_category"],
                    Literal(usage_category, datatype=XSD.string)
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
        self._print(f"Done. File created at: {str(out_destination)}")
        return out_destination
    
    
    def create_importance_statistic_ttl(self) -> Path:
        """This function creates a turtle file containing information
        about how often a plant was associated with a usage related to
        wound healing

        Returns:
            Path: Path to the created turtle file
        """
        
        df: DataFrame = self.df_traditional_usage
        graph = self._get_empty_graph_with_namespaces()
        
        tax_ids: NDArray = df["tax_id"].unique()
        
        # Due to the sparsity of data in the eb_index table we decided to aggregate
        # traditional usage and importance data
        # The disadvantage is you might loose the direct usage to importance correspondence
        # But due to sparsity most entries do not have any usage statistic
        # Thus we decided to create per species one TraditionalUsage node(if it has one)
        # and here in this function per TraditionalUsage node one ImportanceStatistic node
        # The ImportanceStatistic nodes capture use_reports (how often use was reported)
        # and the use_value
        # The importance statistic is still quiet meaningful because we only used
        # entries that have a traditional usage that are somewhat related to wound healing
        # This way you can filter for plants that have a traditional usage related to plants
        # and you can filter for plants species where the traditional usage was reported
        # a certain number of times
        self._print("Creating turtle file for ImportanceStatistic nodes...")
        for tax_id in tax_ids:
            
            df_sub: DataFrame = df[df["tax_id"] == tax_id]
            
            
            if (df_sub["use_reports"] > 0).any():
                total_use_reports: int = int(df_sub["use_reports"].sum())
            else:
                total_use_reports = 0
            
            
            use_values: Series[float] = df_sub["use_value"]
            use_value: float = float(use_values.mean()) if use_values.notna().any() else 0.0
            
            importance_statistic_node: URIRef = namespaces.ethnobot_importance_statistic_ns[str(tax_id)]
            traditional_usage_node: URIRef = namespaces.ethnobot_traditional_usage_ns[str(tax_id)]
            
            graph.add(
                triple=(
                    importance_statistic_node,
                    RDF.type,
                    namespaces.ethnobot_node[c.LABEL_IMPORTANCE_STATISTIC]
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
                    Literal(total_use_reports, datatype=XSD.integer)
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
        
        out_destination: Path = (self.export_to_folder / "importance_statistic.ttl")
        graph.serialize(destination=out_destination, format="ttl")
        self._print(f"Done. File created at: {str(out_destination)}")
        return out_destination
            
    
    def create_turtle_files(self, use_vector_embedding_search: bool|None = None) -> tuple[Path, Path]:
        """This function generates turtle files for both TraditionalUsage and ImportanceStatistic nodes

        Args:
            use_vector_embedding_search (bool | None, optional): True if you want to use it False otherwise. Defaults to None.

        Returns:
            tuple[Path, Path]: paths to the two turtle files
        """
        
        if (use_vector_embedding_search is not None and 
            isinstance(use_vector_embedding_search, bool) and
            self.nlp is not None):
            
            self.use_vector_embedding_search: bool = use_vector_embedding_search
            
        path_importance_statistic_ttl = self.create_importance_statistic_ttl()
        path_traditional_usage_ttl = self.create_traditional_usage_ttl()
        
        return path_importance_statistic_ttl, path_traditional_usage_ttl


    def _get_empty_graph_with_namespaces(self) -> Graph:
        """Initializes and returns an rdf graph instance

        Returns:
            Graph: An rdf graph object
        """

        graph = Graph()

        graph.bind(prefix="relation", namespace=namespaces.ethnobot_relation)
        graph.bind(prefix="importance_statistic", namespace=namespaces.ethnobot_importance_statistic_ns)
        graph.bind(prefix="tax", namespace=namespaces.tax_ns)
        graph.bind(prefix="node", namespace=namespaces.ethnobot_node)
        graph.bind(prefix="traditional_usage", namespace=namespaces.ethnobot_traditional_usage_ns)
        graph.bind(prefix="xs", namespace=XSD)

        return graph
    
    def _get_df_traditional_usage(self) -> DataFrame:
        """This function is the central function to call to get
        the extracted and filtered data from the ethnobot_v1 database.
        The following steps are taken:
        - Querying of the ethnobot_v1 database
        - Filtering of the extracted data
        - Mapping of the scientific name to the corresponding taxonomy id

        Returns:
            DataFrame: Dataframe containing the ethnobot_v1 database data
        """
        self._print("Extract data from ethnobot_v1 database...")
        df: DataFrame = self._extract_traditional_usage_data()
        self._print("Filtering data...")
        df = self._filter_traditional_usage_data(df=df)
        self._print("Mapping scientific names to taxonomy ids...")
        df = self._map_name_ncbi_tax_id(df)
        return df
    
    
    def _extract_traditional_usage_data(self) -> DataFrame:
        """This function queries the ethnobot database. The function retrieves data about the
        traditional usage of a plant specimen, species information and statistics about how often
        the specimen was associated with the traditional usage

        Returns:
            Dataframe: Retrieved information from the database returned in form of a pandas dataframe
        """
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
        for col in df.select_dtypes(include="object", exclude="number"):
            df[col] = df[col].str.lower()

        return df
    
    def _filter_regex(self, df:DataFrame, columns: list[str], keywords: list[str] = None) -> DataFrame:
        """Filters a dataframe containing for keywords using regular expressions.

        Parameters
        ----------
        df : DataFrame
            Dataframe containing traditional usage data from ethnobot database v1
        columns : list[str]
            columns that are queried using the regular expression
        keywords : list[str], optional
            list of keywords that make up the regular expression, by default None

        Returns
        -------
        DataFrame
            Dataframe containing columns indicating a regex match or match of key words "skin" and/or "wound"
        """
        
        if keywords is None:
            keywords = self.key_words_regex
        
        df = df.copy()
        pattern = "|".join(keywords)
        # Each column defined in the columns argument is searched for the keywords. If it contains a keyword True else False
        mask = df[columns].apply(lambda x: x.str.contains(pattern, case=False, regex=True)).any(axis=1)
        df["regex_match"] = mask
        
        # Looks redundant, these queries are there to explicitly mark the columns that contain
        # the keywords "skin" or "wound" exactly
        # This allows us to include other terms that might be inconclusive
        # while clearly marking the plants that contain the most important keywords
        mask_contains_skin: Series[bool] = df[columns].astype(str).apply(lambda x: x.str.contains("skin", case=False, regex=True)).any(axis=1)
        mask_contains_wound: Series[bool] = df[columns].astype(str).apply(lambda x: x.str.contains("wound", case=False, regex=True)).any(axis=1)
        df["has_keyword_skin"] = mask_contains_skin
        df["has_keyword_wound"] = mask_contains_wound
        

        return df
    
    def _filter_using_text_embeddings(self, df: DataFrame, keywords: list[str]) -> DataFrame:
        """This function compares keyword embeddings to embeddings of traditional usage descriptions
        using cosine similarity. This allows identification traditional usages that do not directly
        contain the keywords but are semantically closely related. Only traditional usage terms are
        retained that have > 0.9 cosine similarity to any of the keywords.

        Args:
            df (DataFrame): Pandas dataframe
            keywords (list[str]): List of keywords

        Raises:
            ValueError: If for one of the keywords no valid embedding can be generated

        Returns:
            DataFrame: Dataframe that contains traditional usage terms that have > 0.9 cosine similarity to any
                       of the keywords
        """
        df_filtered: DataFrame = df[~df["regex_match"]].copy()

        # Using the "en_core_web_md" model from the spacy library, keywords are converted to vector embeddings
        
        # The keywords are simply passed through the model "en_core_web_md"
        keywords_result: list = [self.nlp(k)[0] for k in keywords]
        
        # From the return you only take the vector embeddings
        keyword_vectors: NDArray  = np.array([k.vector for k in keywords_result])
        
        # Checks whether any of the keywords cannot be mapped to a valid vector
        if np.any(np.all(keyword_vectors == 0, axis=1)):
            raise ValueError("One of the keywords passed has no valid embedding. Change your choices")
        

        # Then you push all the usage terms through the model
        # In batches of 100 to speed up the embedding
        # Depending on CPU you can choose higher batch sizes
        usage_terms_results: list = list(self.nlp.pipe(df_filtered["usage_term"], batch_size=100))
        
        # Same as for the keywords from the return of the model we only need the vector embeddings
        term_vectors: NDArray = np.array(
            [term.vector if term.has_vector else np.zeros_like(keyword_vectors[0]) for term in usage_terms_results]
        )
    
        cos_sim_match: NDArray = np.zeros(len(term_vectors), dtype=bool)
        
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
        df.loc[df_filtered.index, "cosine_similarity_match"] = pd.Series(cos_sim_match, index=df_filtered.index)

        return df
    
    
    def _filter_traditional_usage_data(self, df: DataFrame) -> DataFrame:
        """Filters out extracted rows from the ethnobot database that have no connection
        to wound healing. 

        Args:
            df (DataFrame): Dataframe containing rows extracted from ethnobot database 

        Returns:
            DataFrame: Dataframe that only contains rows where the traditional usage
                       is somehow related to wound healing
        """
        
        columns_to_search: list[str] = ["usage_term","usage_category"]
        
        keywords_for_vector_embedding: list[str] = ["wound", "skin", "inflammation", "heal"]
        self._print("Filter data using regular expressions...")
        df = self._filter_regex(df, columns=columns_to_search, keywords=self.key_words_regex)
        if self.use_vector_embedding_search:
            self._print("Filter data using text embeddings...")
            df = self._filter_using_text_embeddings(df, keywords=keywords_for_vector_embedding)
            # Keep only the rows that have a regex or cosine_similarity_match
            df = df[df["regex_match"] | df["cosine_similarity_match"]]
        else:
            df = df[df["regex_match"]]
        
        
        # After trying out the vector embedding filtering we
        # Noticed that some keywords unrelated to wound healing often matched with the embedding approach
        # We simply filter out the words we noticed and that are clearly wrong and of high frequency
        words_exclude: list[str] = ["stomach", "throat", "abdominal"]
        pattern: str = "|".join(words_exclude)
        
        # Tries to match the pattern to any entry in column "usage_term" or "usage_category"
        # If there is any match then True else False
        mask: Series[bool] = df[["usage_term","usage_category"]].apply(lambda x: x.str.contains(pattern, case=False, regex=True)).any(axis=1)

        # We exclude the rows that where matched
        df = df[~mask]
        
        return df.copy()
    
    
    def _map_name_ncbi_tax_id(self, df:DataFrame) -> DataFrame:
        """Function maps the scientific names pf plants recovered from the ethnobot database
        to their taxonomy id. This allows the later mapping of TraditionalUsage nodes to
        existing nodes referencing the same taxonomy id in the knowledge graph. The function
        also filters out all rows where no scientific name can be found or where the scientific name
        has no valid mapping in the ncbi taxonomy.

        Args:
            df (DataFrame): Dataframe containing columns for traditional usage and scientific name

        Returns:
            DataFrame: Updated Dataframe containing a "tax_id" column
        """
        df = df.copy()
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

        
    def _get_ncbi_tax_id_table(self,
                               data_dir: str|Path = None,
                               ncbi_taxonomy_url: str = None) -> dict[str, int]:
        
        """Function creates a dictionary that maps the scientific name of a species
        to its ncbi taxonomy id. This dictionary is used to map the scientific names of plants. To their
        taxonomy id.

        Args:
            data_dir (str|Path, optional): Path to the data folder. Defaults to None.
            ncbi_taxonomy_url (str, optional): url that points to the ncbi taxonomy datafile. Defaults to None.

        Returns:
            dict[str, int]: Dictionary that maps the scientific name of a species to its taxonomy id
        """
        
        if ncbi_taxonomy_url is None:
            ncbi_taxonomy_url = self.ncbi_taxonomy_url
        if data_dir is None:
            data_dir = self.path_data_folder
            
        zip_file_path: Path = Path(data_dir) / "taxdmp.zip"
        names_file_path: Path = Path(data_dir) / "names.dmp"

        # Download and extraction of the ncbi taxonomy data
        # linking scientific name and taxonomy id
        if not names_file_path.exists():
            try:
                urllib.request.urlretrieve(ncbi_taxonomy_url, zip_file_path)
            except Exception:
                response = requests.get(ncbi_taxonomy_url, headers={"User-Agent": "Mozilla/5.0"})
                with open(zip_file_path, "wb") as f:
                    f.write(response.content)
                    
            with zipfile.ZipFile(zip_file_path, "r") as z:
                z.extract("names.dmp", data_dir)
            zip_file_path.unlink()
        
        # Read data to a dataframe
        df: DataFrame = pd.read_csv(
            filepath_or_buffer=names_file_path,
            sep="|",
            usecols=[0, 1, 3],
            names=["tax_id", "name", "name_class"],
        )
   
        cols = ["name", "name_class"]
        df[cols] = df[cols].apply(lambda x: x.str.strip().str.lower())
        df = df[df["name_class"] == "scientific name"]

        # Create dictionary that maps: scientific name -> taxonomy id
        sci_name_tax_id_mapper: dict[str, int] = dict(zip(df["name"], df["tax_id"]))
        return sci_name_tax_id_mapper
        

    