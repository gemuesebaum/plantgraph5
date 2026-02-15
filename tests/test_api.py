import os 

import pytest 
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm.session import Session

from plantgraph5.api.main import app, get_session
# from plantgraph5.manager.manager import DbManager

# Create a new test database engine (SQLite in-memory for testing)
test_engine = create_engine("sqlite:///tests/db/test.db")
TestSessionLocal = sessionmaker(bind=test_engine)

# Dependency override to use test database
def override_get_db():
    db: Session = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()

# Apply the override to the FastAPI dependency
app.dependency_overrides[get_session] = override_get_db

@pytest.fixture()
def client_with_data() -> TestClient:
    # Create tables in the test database
    path_data_folder = os.path.join("tests", "data")
    # Here you would add code to populate the test database with necessary data, will add as soon Ari is finished
    return TestClient(app)

def test_server(client_with_data: TestClient) -> None:
    response = client_with_data.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "API is healthy, up and running!"}