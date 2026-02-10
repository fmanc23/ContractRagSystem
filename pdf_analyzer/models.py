from sqlalchemy import Column, Integer, String, Date, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.types import UserDefinedType

Base = declarative_base()

class Vector(UserDefinedType):
    def __init__(self, dim=None):
        self.dim = dim
        
    def get_col_spec(self, **kw):
        if self.dim:
            return f"vector({self.dim})"
        return "vector"
    
    def bind_processor(self, dialect):
        def process(value):
            return value
        return process

    def result_processor(self, dialect, coltype):
        def process(value):
            return value
        return process

class Contract(Base):
    __tablename__ = 'contracts'

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    creation_date = Column(Date, nullable=False)
    expiration_date = Column(Date)
    text_content = Column(Text, nullable=False)
    text_length = Column(Integer, nullable=False)
    embedding_vector = Column(Vector(768), nullable=False)