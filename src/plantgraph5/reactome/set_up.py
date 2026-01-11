"""
Function for converting the reactome data (in form of a .sql file) into an sqllite/mysql db that is queryable via sqlalchemy
"""


from sqlalchemy import create_engine

class ReactomeDbCreator:
    
    def __init__(self, url:str = ):
        self.db_url = 