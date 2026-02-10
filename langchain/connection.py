from urllib.parse import urlparse
from contextlib import contextmanager
import psycopg2
import time
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import QueuePool
from log import Log

class DatabaseConnection:
    """
    Classe per la gestione delle connessioni al database con:
    - Connection pooling ottimizzato
    - Gestione contestuale delle sessioni
    - Supporto a query vettoriali
    - Retry automatico
    - Monitoring avanzato
    """
    
    def __init__(self, connection_string):
        try:
            # Configurazione retry
            self.max_retries = 3
            self.retry_delay = 1
            
            # Configurazione ottimizzata per PostgreSQL
            self.engine = create_engine(
                connection_string,
                poolclass=QueuePool,
                pool_size=10,
                max_overflow=20,
                pool_recycle=3600,
                pool_pre_ping=True,
                echo=False,
                connect_args={
                    'connect_timeout': 10,
                    'application_name': 'ContractAI'
                }
            )
            
            # Event listener per monitoring
            @event.listens_for(self.engine, "connect")
            def set_connection_options(dbapi_connection, connection_record):
                Log.update_log("Nuova connessione database stabilita")
                # Ottimizzazioni aggiuntive per PostgreSQL
                with dbapi_connection.cursor() as cursor:
                    cursor.execute("SET synchronous_commit = off")
            
            @event.listens_for(self.engine, "checkout")
            def receive_checkout(dbapi_connection, connection_record, connection_proxy):
                Log.update_log("Connessione estratta dal pool")
            
            @event.listens_for(self.engine, "checkin")
            def receive_checkin(dbapi_connection, connection_record):
                Log.update_log("Connessione restituita al pool")
            
            # Session factory thread-safe
            self.SessionLocal = scoped_session(
                sessionmaker(
                    bind=self.engine,
                    autoflush=False,
                    expire_on_commit=False
                )
            )
            
            # Parsing sicuro della connection string
            self.db_params = self._parse_connection_string(connection_string)
            
            Log.update_log("Connessione al database inizializzata con successo")
        except Exception as e:
            Log.update_log(f"Errore inizializzazione database: {e}")
            raise

    def _parse_connection_string(self, conn_str):
        """Estrazione sicura dei parametri di connessione"""
        parsed = urlparse(conn_str.replace('postgresql://', 'http://'))
        return {
            'dbname': parsed.path.strip('/'),
            'user': parsed.username,
            'password': parsed.password,
            'host': parsed.hostname,
            'port': parsed.port or 5432,
            'connect_timeout': 10
        }

    @contextmanager
    def get_session(self):
        """
        Fornisce una sessione tramite context manager per gestione automatica.
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            Log.update_log(f"Errore transazione: {e}")
            raise
        finally:
            session.close()

    @contextmanager
    def get_psycopg2_connection(self):
        """
        Context manager per connessioni psycopg2 con retry automatico.
        """
        conn = None
        for attempt in range(self.max_retries):
            try:
                conn = psycopg2.connect(**self.db_params)
                conn.autocommit = True
                yield conn
                break
            except psycopg2.Error as e:
                if conn:
                    conn.close()
                    conn = None
                
                if attempt == self.max_retries - 1:
                    Log.update_log(f"Errore psycopg2 dopo {self.max_retries} tentativi: {e}")
                    raise
                
                Log.update_log(f"Tentativo {attempt + 1} fallito: {e}")
                time.sleep(self.retry_delay * (2 ** attempt))
            finally:
                if conn:
                    conn.close()

    def check_connection(self, model_class=None):
        """
        Verifica della connessione al database con retry automatico.
        Args:
            model_class: Opzionale, verifica anche la presenza di record
        Returns:
            tuple: (bool connessione_attiva, int numero_record)
        """
        for attempt in range(self.max_retries):
            try:
                with self.get_session() as session:
                    count = session.query(model_class).count() if model_class else 1
                    Log.update_log(f"Check connessione: {count} record trovati")
                    return True, count
            except Exception as e:
                if attempt == self.max_retries - 1:
                    Log.update_log(f"Errore verifica connessione dopo {self.max_retries} tentativi: {e}")
                    return False, 0
                
                Log.update_log(f"Tentativo {attempt + 1} fallito: {e}")
                time.sleep(self.retry_delay * (2 ** attempt))
        
        return False, 0

    def execute_with_retry(self, query, params=None):
        """Esegue query con retry automatico"""
        for attempt in range(self.max_retries):
            try:
                return self.execute_vector_query(query, params)
            except Exception as e:
                if attempt == self.max_retries - 1:
                    Log.update_log(f"Query fallita dopo {self.max_retries} tentativi: {e}")
                    raise
                
                Log.update_log(f"Tentativo {attempt + 1} fallito: {e}")
                time.sleep(self.retry_delay * (2 ** attempt))

    def execute_vector_query(self, query, params=None):
        """
        Esegue query vettoriali con gestione errori ottimizzata.
        Supporta sia query SELECT che operazioni di modifica.
        """
        try:
            with self.get_psycopg2_connection() as conn:
                with conn.cursor() as cur:
                    start_time = time.time()
                    cur.execute(query, params or ())
                    execution_time = time.time() - start_time
                    
                    Log.update_log(f"Query eseguita in {execution_time:.3f}s")
                    
                    if query.strip().upper().startswith("SELECT"):
                        result = cur.fetchall()
                        Log.update_log(f"Query SELECT restituita {len(result)} righe")
                        return result
                    else:
                        Log.update_log(f"Query di modifica ha interessato {cur.rowcount} righe")
                        return cur.rowcount
        except psycopg2.Error as e:
            Log.update_log(f"Errore query vettoriale: {e}\nQuery: {query}\nParams: {params}")
            return None

    def get_pool_status(self):
        """
        Restituisce informazioni sullo stato del pool di connessioni.
        """
        pool = self.engine.pool
        return {
            'size': pool.size(),
            'checked_in': pool.checkedin(),
            'checked_out': pool.checkedout(),
            'overflow': pool.overflow()
        }

    def close_all_connections(self):
        """
        Chiude tutte le connessioni e dispone del pool.
        """
        try:
            self.SessionLocal.remove()
            self.engine.dispose()
            Log.update_log("Tutte le connessioni database sono state chiuse")
        except Exception as e:
            Log.update_log(f"Errore chiusura connessioni: {e}")

    def __enter__(self):
        """Supporto per context manager a livello di classe"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Pulizia automatica quando si esce dal context manager"""
        self.close_all_connections()