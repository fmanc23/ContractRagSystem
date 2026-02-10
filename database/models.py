from sqlalchemy import Column, Integer, String, Date, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.types import UserDefinedType

# Definizione del tipo Vector per pgvector
class Vector(UserDefinedType):
    """
    Tipo Vector per supportare la funzionalità pgvector in SQLAlchemy.
    """
    def get_col_spec(self, **kw):
        return "vector"

    def bind_processor(self, dialect):
        def process(value):
            return value
        return process

    def result_processor(self, dialect, coltype):
        def process(value):
            return value
        return process

Base = declarative_base()

class Contratto(Base):
    """
    Definizione della classe Contratto che rappresenta la tabella 'contratti' nel database.
    Include il supporto per gli embedding vettoriali tramite pgvector.
    """
    __tablename__ = 'contratto'
    id = Column(Integer, primary_key=True)
    titolo = Column(String)
    data_creazione = Column(Date)
    data_scadenza = Column(Date)
    parti_coinvolte = Column(Text)
    clausole = Column(Text)
    categoria = Column(String)
    annotazioni = Column(Text)
    embedding = Column(Vector)