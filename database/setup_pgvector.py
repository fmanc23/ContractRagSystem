# Script di setup dell'ambiente pgvector
# Eseguire questo script per preparare il database con pgvector

import psycopg2
import sys
from urllib.parse import urlparse
from config import config
from log import Log

def setup_pgvector(connection_string):
    """
    Configura l'ambiente pgvector:
    1. Verifica che l'estensione pgvector sia installata o la installa
    2. Verifica che la tabella contratto sia configurata correttamente

    Args:
        connection_string (str): Stringa di connessione al database
    
    Returns:
        bool: True se la configurazione è andata a buon fine
    """
    try:
        # Estrai i parametri di connessione
        parsed = urlparse(connection_string.replace('postgresql://', 'http://'))
        db_params = {
            'dbname': parsed.path.strip('/'),
            'user': parsed.username,
            'password': parsed.password,
            'host': parsed.hostname,
            'port': parsed.port or 5432
        }
        
        # Connessione al database
        print("Connessione al database PostgreSQL...")
        conn = psycopg2.connect(**db_params)
        conn.autocommit = True
        cur = conn.cursor()
        
        # 1. Verifica/installa l'estensione pgvector
        print("Verifica dell'estensione pgvector...")
        cur.execute("SELECT * FROM pg_extension WHERE extname = 'vector';")
        if not cur.fetchone():
            print("Installazione dell'estensione pgvector...")
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            print("✅ Estensione pgvector installata con successo")
        else:
            print("✅ L'estensione pgvector è già installata")
        
        # 2. Verifica che la tabella contratto esista
        print("Verifica della tabella contratto...")
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'contratto'
            );
        """)
        if not cur.fetchone()[0]:
            print("❌ La tabella contratto non esiste nel database!")
            print("   Devi prima creare la tabella prima di continuare.")
            return False
        
        # 3. Verifica il tipo della colonna embedding
        print("Verifica della colonna embedding...")
        cur.execute("""
            SELECT data_type, udt_name
            FROM information_schema.columns 
            WHERE table_name = 'contratto' AND column_name = 'embedding';
        """)
        column_info = cur.fetchone()
        
        if not column_info:
            print("La colonna embedding non esiste. Aggiunta in corso...")
            cur.execute("ALTER TABLE contratto ADD COLUMN embedding vector;")
            print("✅ Colonna embedding aggiunta con successo")
        elif column_info[1] != 'vector':
            print(f"❌ La colonna embedding è di tipo {column_info[0]} (udt: {column_info[1]}), ma dovrebbe essere di tipo vector!")
            print("Esecuzione della migrazione del tipo di dato...")
            
            # Backup della colonna esistente se contiene dati
            cur.execute("ALTER TABLE contratto RENAME COLUMN embedding TO embedding_old;")
            
            # Crea nuova colonna di tipo vector
            cur.execute("ALTER TABLE contratto ADD COLUMN embedding vector;")
            
            print("✅ Colonna embedding ricreata con tipo vector")
        else:
            print("✅ La colonna embedding è già configurata correttamente (tipo: vector)")
        
        # 4. Verifica/crea indici per migliorare le prestazioni
        print("Verifica degli indici pgvector...")
        cur.execute("""
            SELECT indexname FROM pg_indexes 
            WHERE tablename = 'contratto' AND indexname = 'contratto_embedding_idx';
        """)
        if not cur.fetchone():
            print("Creazione dell'indice per la ricerca per similarità...")
            cur.execute("""
                CREATE INDEX IF NOT EXISTS contratto_embedding_idx 
                ON contratto USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100);
            """)
            print("✅ Indice per la ricerca vettoriale creato con successo")
        else:
            print("✅ L'indice per la ricerca vettoriale è già configurato")
        
        print("\n✅ Configurazione pgvector completata con successo!")
        print("Ora puoi utilizzare le funzionalità di ricerca vettoriale nel tuo sistema.")
        
        # Chiusura della connessione
        cur.close()
        conn.close()
        return True
        
    except psycopg2.Error as e:
        print(f"❌ Errore PostgreSQL: {e}")
        return False
    except Exception as e:
        print(f"❌ Errore imprevisto: {e}")
        return False

if __name__ == "__main__":
    print("=== Setup dell'ambiente pgvector ===")
    
    # Recupera la stringa di connessione dalla configurazione
    db_url = config.get('database_url')
    
    if not db_url:
        print("❌ Stringa di connessione al database non trovata nella configurazione!")
        sys.exit(1)
    
    success = setup_pgvector(db_url)
    
    if not success:
        print("\n❌ Configurazione non completata. Risolvi gli errori prima di continuare.")
        sys.exit(1)
    
    print("\nPuoi ora procedere con l'utilizzo del sistema di retrieval.")