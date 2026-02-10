from sqlalchemy import Column, Integer, String, Date, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.types import UserDefinedType

Base = declarative_base()

# Definizione del tipo Vector per pgvector
class Vector(UserDefinedType):
    """
    Tipo Vector per pgvector con conversione esplicita dei tipi.
    """
    def get_col_spec(self, **kw):
        return "vector"

    def bind_processor(self, dialect):
        def process(value):
            if value is None:
                return None
            # Converte da lista Python a formato array PostgreSQL
            return "[" + ",".join(str(float(v)) for v in value) + "]"
        return process

    def result_processor(self, dialect, coltype):
        def process(value):
            if value is None:
                return None
            # Converte da stringa PostgreSQL a lista Python
            return [float(v) for v in value.strip("[]").split(",")]
        return process

Base = declarative_base()

class Contract(Base):
    """
    Definizione della classe Contract che rappresenta la tabella 'contracts' nel database.
    Include il supporto per gli embedding vettoriali tramite pgvector.
    """
    __tablename__ = 'contracts'
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    creation_date = Column(Date, nullable=False)
    expiration_date = Column(Date)
    text_content = Column(Text)
    text_length = Column(Integer)
    embedding_vector = Column(Vector)