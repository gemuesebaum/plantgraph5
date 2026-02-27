from plantgraph5.constants import SQLITE_ETHNOBOT_V1_CONN_STR, PATH_PROJECT_ROOT

import os

from sqlalchemy import create_engine

from plantgraph5.ethnobot_v1 import models as ethnobot_v1_models
from plantgraph5.ethnobot_v1.turtle import TurtleCreatorEthnobot

class TestEthnobotV1Turtles:
    def test_create_turtle_files_from_sqlite(self) -> None:
        """Test the creation of Turtle files from the subset of data in the test database."""
        # First, create the tests/turtles folder if it doesn't exist yet
        test_turtle_folder = os.path.join(PATH_PROJECT_ROOT, "tests", "turtles")
        if not os.path.exists(test_turtle_folder):
            os.makedirs(test_turtle_folder)

        # Also, if the two turtle files already exist in the turtle folder, remove them first
        if os.path.exists(os.path.join(test_turtle_folder, "importance_statistic.ttl")):
            os.remove(os.path.join(test_turtle_folder, "importance_statistic.ttl"))
        if os.path.exists(os.path.join(test_turtle_folder, "traditional_usage.ttl")):     
            os.remove(os.path.join(test_turtle_folder, "traditional_usage.ttl"))

        # See if the database file actually exists
        assert os.path.exists(PATH_PROJECT_ROOT / "dbs" / "ethnobot_v1.db"), f"Test database file should exist at {PATH_PROJECT_ROOT / 'dbs' / 'ethnobot_v1.db'}, but it does not. Try using the API or running the API tests to download it."

        ethnobot_v1_sqlite_engine = create_engine(SQLITE_ETHNOBOT_V1_CONN_STR)

        turtle_creator = TurtleCreatorEthnobot(
        engine=ethnobot_v1_sqlite_engine, 
        export_to_folder=test_turtle_folder, 
        use_vector_embedding_search=False)
        path_importance_ttl, path_traditional_usage_ttl = turtle_creator.create_turtle_files()
        # Check if the Turtle files were created
        assert os.path.exists(path_importance_ttl), f"Turtle file for importance should have been created at {path_importance_ttl}, but it does not exist."
        assert os.path.exists(path_traditional_usage_ttl), f"Turtle file for traditional usage should have been created at {path_traditional_usage_ttl}, but it does not exist."