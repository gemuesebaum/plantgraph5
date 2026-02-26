from plantgraph5.api.main import app

import pytest 
from fastapi.testclient import TestClient


@pytest.fixture()
def client_with_data() -> TestClient:
    """ Create a Test Client with Data (the API will infer this itself in this case) that can be used for testing. Binds to the FastAPI app to easily query it."""
    return TestClient(app)

def test_server(client_with_data: TestClient) -> None:
    """ Test the root endpoint to check if the server is running and responding correctly. """
    response = client_with_data.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "API is healthy, up and running!"}

class TestDownloads:
    """Test if the downloads of both ethnobot databases work correctly"""
    def test_ethnobot_v1_download(self, client_with_data: TestClient) -> None:
        """ Test the download endpoint for Ethnobot V1. This downloads the data into the dbs/ folder outside of the tests directory. """
        response = client_with_data.get("/ethnobot_v1/download?force_download=true")
        assert response.status_code == 200
        assert response.json() == {"message": "Ethnobot V1 data in SQLITE database format downloaded successfully!"}

    def test_ethnobot_v2_download(self, client_with_data: TestClient) -> None:
        """ Test the download endpoint for Ethnobot V2. This downloads the data into the dbs/ folder outside of the tests directory. """
        response = client_with_data.get("/ethnobot_v2/download?force_download=true")
        assert response.status_code == 200
        assert response.json() == {"message": "Ethnobot V2 data in SQLITE database format downloaded successfully!"}

class TestQueries:
    """Test if the API endpoints and models work by querying the two ethnobot databases"""
    def test_ethnobot_v1_all_plants(self, client_with_data: TestClient) -> None:
        """Test the population of the test database and the retrieval of data from the API by querying the traditional usage endpoint for all plants with default limit and offset."""
        response = client_with_data.get("/ethnobot_v1/plants/traditional_usage")
        assert response.status_code == 200
        assert len(response.json()) == 10 # Since the default limit is 10

    def test_ethnobot_v1_all_plants_limit(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the traditional usage endpoint for all plants with a specific limit."""
        response = client_with_data.get("/ethnobot_v1/plants/traditional_usage?limit=3")
        assert response.status_code == 200
        assert len(response.json()) == 3 # Since the limit is 3

    def test_ethnobot_v1_all_plants_offset(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the traditional usage endpoint for all plants with a specific offset."""
        response = client_with_data.get("/ethnobot_v1/plants/traditional_usage?offset=5")
        assert response.status_code == 200
        assert len(response.json()) == 10 # Since the default limit is 10

    def test_ethnobot_v1_all_plants_limit_offset(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the traditional usage endpoint for all plants with a specific limit and offset. We can now expect 2 specific results which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v1/plants/traditional_usage?limit=2&offset=2")
        assert response.status_code == 200
        expected = [
        {
            "scientific_name": "Citrus",
            "usage_term": "health preventive properties",
            "ontology_id": "ethusg:01",
            "usage_type": "medicinal"
        },
        {
            "scientific_name": "Rosa",
            "usage_term": "health preventive properties",
            "ontology_id": "ethusg:01",
            "usage_type": "medicinal"
        }
        ]
        assert response.json() == expected
        
    def test_ethnobot_v1_specific_query(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the traditional usage endpoint for a specific plant with a specific limit and offset. We can now expect 2 specific results which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v1/plants/traditional_usage?plant_name=Achillea%20millefolium&limit=2&offset=0")
        assert response.status_code == 200
        expected = [
        {
            "scientific_name": "Achillea millefolium",
            "usage_term": "health preventive properties",
            "ontology_id": "ethusg:01",
            "usage_type": "medicinal"
        },
        {
            "scientific_name": "Achillea millefolium",
            "usage_term": "Immune enhancer",
            "ontology_id": "https://bioregistry.io/icd11:1954798891",
            "usage_type": "medicinal"
        }
        ]
        assert response.json() == expected

    def test_ethnobot_v2_articles(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the articles endpoint for all articles with default limit and offset."""
        response = client_with_data.get("/ethnobot_v2/articles")
        assert response.status_code == 200
        assert len(response.json()) == 10

    def test_ethnobot_v2_specific_article(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the articles endpoint for a specific article with a specific pmcid. We can now expect 1 specific result which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v2/articles?pmcid=3998745")
        assert response.status_code == 200
        expected = [
        {
            "doi": "10.1186/1746-4269-10-31",
            "pmid": 24685013,
            "abstract": "\n        ",
            "pmcid": 3998745,
            "title": "Resilience at the border: traditional botanical knowledge among Macedonians and Albanians living in Gollobordo, Eastern Albania",
            "journal_id": 1
        }
        ]
        assert response.json() == expected

    def test_ethnobot_v2_journals(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the journals endpoint for all journals with default limit and offset."""
        response = client_with_data.get("/ethnobot_v2/journals")
        assert response.status_code == 200
        assert len(response.json()) == 10
    
    def test_ethnobot_v2_specific_journal(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the journals endpoint for a specific journal with a specific id. We can now expect 1 specific result which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v2/journals/?id=1")
        assert response.status_code == 200
        expected = [
        {
            "id": 1,
            "iso_abbrev": "J Ethnobiol Ethnomed",
            "nlm_ta": "J Ethnobiol Ethnomed",
            "publisher_identifier": None
        }
        ]
        assert response.json() == expected
    
    def test_ethnobot_v2_tables(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the tables endpoint for all tables with default limit and offset."""
        response = client_with_data.get("/ethnobot_v2/tables")
        assert response.status_code == 200
        assert len(response.json()) == 10
    
    def test_ethnobot_v2_specific_table(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the tables endpoint for a specific table with a specific id. We can now expect 1 specific result which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v2/tables?table_id=108")
        assert response.status_code == 200
        expected = [
        {
            "html": "<table-wrap xmlns:mml=\"http://www.w3.org/1998/Math/MathML\" xmlns:xlink=\"http://www.w3.org/1999/xlink\" id=\"Tab5\"><label>Table 5</label><caption><p>Correlation coefficient between frequency of citation (FC) and use reports (UR)</p></caption><table frame=\"hsides\" rules=\"groups\"><thead><tr><th colspan=\"3\">Correlations</th></tr><tr><th>Variables</th><th>UR</th><th>FC</th></tr></thead><tbody><tr><td colspan=\"3\">UR</td></tr><tr><td>&#160;Pearson Correlation</td><td>1</td><td>0.973<sup>**</sup></td></tr><tr><td>&#160;Sig. (two-tailed)</td><td/><td>0.000</td></tr><tr><td>&#160;<italic>N</italic></td><td>129</td><td>129</td></tr><tr><td colspan=\"3\">FC</td></tr><tr><td>&#160;Pearson Correlation</td><td>0.973<sup>**</sup></td><td>1</td></tr><tr><td>&#160;Sig. (two-tailed)</td><td>0.000</td><td/></tr><tr><td>&#160;<italic>N</italic></td><td>129</td><td>129</td></tr></tbody></table><table-wrap-foot><p>**Correlation is significant at the 0.01 level (two-tailed)</p><p><italic>r</italic><sup>2</sup>&#8201;=&#8201;0.947</p></table-wrap-foot></table-wrap>",
            "article_id": 6359778,
            "id": 108
        }
        ]
        assert response.json() == expected

    def tesst_ethnobot_v2_plants(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the plants endpoint for all plants with default limit and offset."""
        response = client_with_data.get("/ethnobot_v2/plants")
        assert response.status_code == 200
        assert len(response.json()) == 10

    def test_ethnobot_v2_specific_plant(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the plants endpoint for a specific plant with a specific name. We can now expect 1 specific result which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v2/plants/?plant_name=Achillea%20millefolium&limit=1")
        assert response.status_code == 200
        expected = [
        {
            "ipni": "2294-2",
            "taxon": "Achillea millefolium",
            "disease": "Anti-diarrhoealStomach painAnti-diabeticEczema",
            "table_id": 40,
            "index": 197
        }
        ]
        assert response.json() == expected

    def test_ethnobot_v2_specific_plant_table_disease_article(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the plants endpoint for a specific plant with a specific name and retrieving the associated table, disease and article information. We can now expect 1 specific result which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v2/plants/with_tables_and_diseases/?plant_name=Achillea%20millefolium&limit=1&offset=0")
        assert response.status_code == 200
        expected = [
        {
            "table_id": 40,
            "taxon": "Achillea millefolium",
            "ipni": "2294-2",
            "disease": "Anti-diarrhoealStomach painAnti-diabeticEczema",
            "article_id": 3285519
        }
        ]
        assert response.json() == expected

    def test_ethnobot_v2_diseases(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the diseases endpoint for all diseases with default limit and offset."""
        response = client_with_data.get("/ethnobot_v2/diseases")
        assert response.status_code == 200
        assert len(response.json()) == 10

    def test_ethnobot_v2_specific_disease(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the diseases endpoint for a specific disease with a specific name. We can now expect 1 specific result which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v2/diseases/?disease_name=wound%20healing&limit=1&offset=0")
        assert response.status_code == 200
        expected = [
        {
            "table_id": 249,
            "index": 1715,
            "ipni": "599719-1",
            "taxon": "Myrtus communis",
            "disease": "Wound healing"
        }
        ]
        assert response.json() == expected

    def test_ethnobot_v2_specific_disease_with_plant_article(self, client_with_data: TestClient) -> None:
        """Test the retrieval of data from the API by querying the diseases endpoint for a specific disease with a specific name and retrieving the associated plant and article information. We can now expect 1 specific result which we explicitly look for."""
        response = client_with_data.get("/ethnobot_v2/diseases/with_plants_and_articles/?disease_name=Wound%20healing&limit=1&offset=0")
        assert response.status_code == 200
        expected = [
        {
            "TableDiseaseTaxon": {
            "ipni": "599719-1",
            "taxon": "Myrtus communis",
            "disease": "Wound healing",
            "table_id": 249,
            "index": 1715
            },
            "table_id": 249,
            "pmcid": 11232275,
            "doi": "10.1186/s13002-024-00704-w"
        }
        ]
        assert response.json() == expected