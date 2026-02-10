import psycopg2
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from urllib.parse import urlparse
from log import Log

class DatabaseConnection:
    """
    Classe per gestire le connessioni al database, supportando sia SQLAlchemy che psycopg2.
    Centralizza la gestione delle credenziali e delle connessioni.
    """
    
    def __init__(self, connection_string):
        """
        Inizializza le connessioni al database.
        
        Args:
            connection_string (str): Stringa di connessione SQLAlchemy
        """
        try:
            # Salva la stringa di connessione
            self.db_connection_string = connection_string

            # Estrai i parametri di connessione per psycopg2
            # Parsing della stringa di connessione SQLAlchemy
            parsed = urlparse(self.db_connection_string.replace('postgresql://', 'http://'))

            # Estrai le credenziali
            self.db_params = {
                'dbname': parsed.path.strip('/'),
                'user': parsed.username,
                'password': parsed.password,
                'host': parsed.hostname,
                'port': parsed.port or 5432
            }

            # Inizializza SQLAlchemy
            self.engine = create_engine(self.db_connection_string)
            self.SessionLocal = sessionmaker(bind=self.engine)

            Log.update_log("Connessione al database inizializzata con successo")
        except Exception as e:
            Log.update_log(f"Errore durante l'inizializzazione della connessione al database: {e}")
            raise

    def get_session(self):
        """
        Crea e restituisce una nuova sessione SQLAlchemy.
        
        Returns:
            sqlalchemy.orm.Session: Sessione SQLAlchemy
        """
        return self.SessionLocal()

    def get_psycopg2_connection(self):
        """
        Crea una connessione psycopg2 usando le credenziali configurate.
        
        Returns:
            psycopg2.connection: Oggetto connessione a PostgreSQL
        """
        try:
            conn = psycopg2.connect(**self.db_params)
            conn.autocommit = True
            return conn
        except psycopg2.Error as e:
            Log.update_log(f"Errore di connessione psycopg2: {e}")
            raise

    def check_connection(self, model_class):
        """
        Verifica la connessione al database e controlla se ci sono record di un determinato modello.
        
        Args:
            model_class: Classe del modello SQLAlchemy da controllare
            
        Returns:
            tuple: (is_connected, count) - boolean che indica se la connessione è attiva e numero di record
        """
        session = None
        try:
            session = self.get_session()
            count = session.query(model_class).count()
            Log.update_log(f"Connessione al database verificata: {count} record disponibili")
            return True, count
        except Exception as e:
            Log.update_log(f"Errore durante la verifica della connessione al database: {e}")
            return False, 0
        finally:
            if session:
                session.close()

    def execute_vector_query(self, query, params=None):
        """
        Esegue una query che coinvolge operazioni vettoriali usando psycopg2.
        
        Args:
            query (str): Query SQL da eseguire
            params (tuple, optional): Parametri per la query
            
        Returns:
            list: Lista di risultati, o None in caso di errore
        """
        conn = None
        try:
            conn = self.get_psycopg2_connection()
            cur = conn.cursor()

            if params:
                cur.execute(query, params)
            else:
                cur.execute(query)

            # Controlla se la query è di tipo SELECT
            if query.strip().upper().startswith("SELECT"):
                return cur.fetchall()
            else:
                return cur.rowcount
        except psycopg2.Error as e:
            Log.update_log(f"Errore PostgreSQL durante l'esecuzione della query: {e}")
            return None
        except Exception as e:
            Log.update_log(f"Errore imprevisto durante l'esecuzione della query: {e}")
            return None
        finally:
            if conn:
                conn.close()