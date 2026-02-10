import os
import json
from datetime import datetime
from sqlalchemy.ext.declarative import declarative_base
from connection import DatabaseConnection
from log import Log
from config import config
from models import Contract

Base = declarative_base()

class EmbeddingLoader:
    """
    Classe semplificata per caricare gli embedding da file JSON nel database PostgreSQL.
    Si occupa solo del caricamento e della creazione della tabella se necessaria.
    Utilizza il modello Contratto esistente.
    """

    def __init__(self, connection_string=None):
        """
        Inizializza il loader per gli embedding.
        
        Args:
            connection_string (str, optional): Stringa di connessione al database.
                                             Se non fornita, usa quella dalla configurazione.
        """
        try:
            # Usa la stringa di connessione fornita o quella dalla configurazione
            if connection_string is None:
                connection_string = config.get('database_url')
                if not connection_string:
                    raise ValueError("Stringa di connessione al database non trovata nella configurazione")

            # Inizializza la connessione al database
            self.db_connection = DatabaseConnection(connection_string)
            Log.update_log("EmbeddingLoader inizializzato con successo")
            
        except Exception as e:
            Log.update_log(f"Errore durante l'inizializzazione di EmbeddingLoader: {e}")
            raise

    def load_embedding_from_file(self, embedding_file_path, overwrite=False):
        """
        Carica un singolo file di embedding nel database usando il modello Contratto.
        
        Args:
            embedding_file_path (str): Percorso del file JSON contenente l'embedding
            overwrite (bool, optional): Se sovrascrivere record esistenti. Default False.
            
        Returns:
            bool: True se il caricamento è avvenuto con successo, False se saltato
            
        Raises:
            FileNotFoundError: Se il file non esiste
            ValueError: Se il file non contiene dati validi
        """
        session = None
        try:
            # Verificare che il file esista
            if not os.path.exists(embedding_file_path):
                raise FileNotFoundError(f"Il file {embedding_file_path} non esiste")

            # Caricare i dati dell'embedding dal file JSON
            try:
                with open(embedding_file_path, 'r', encoding='utf-8') as f:
                    embedding_data = json.load(f)
            except json.JSONDecodeError as e:
                raise ValueError(f"Errore nel parsing del file JSON: {e}")
            except Exception as e:
                raise ValueError(f"Errore nella lettura del file: {e}")

            # Validare i dati dell'embedding
            required_fields = ['original_file', 'text', 'embedding']
            for field in required_fields:
                if field not in embedding_data:
                    raise ValueError(f"Campo obbligatorio '{field}' mancante nei dati dell'embedding")

            # Estrarre informazioni dal nome del file
            original_filename = embedding_data['original_file']
            
            # Creare un titolo dal nome del file
            title = os.path.splitext(original_filename)[0]
            if '_parte_' in title:
                # Se è un file partizionato, mantieni l'informazione della parte nel titolo
                title = title.replace('_parte_', ' - Parte ')

            # Iniziare una sessione del database
            session = self.db_connection.get_session()

            # Verificare se esiste già un record per questo contratto
            existing_record = session.query(Contract).filter(
                Contract.title == title
            ).first()

            if existing_record and not overwrite:
                Log.update_log(f"Contratto con titolo '{title}' già esistente nel database, viene saltato.")
                return False

            # Parsare la data di generazione (opzionale)
            data_creazione = datetime.now().date()
            if 'generated_date' in embedding_data:
                try:
                    generated_datetime = datetime.strptime(embedding_data['generated_date'], "%Y-%m-%d %H:%M:%S")
                    data_creazione = generated_datetime.date()
                except ValueError:
                    try:
                        generated_datetime = datetime.fromisoformat(embedding_data['generated_date'].replace('Z', '+00:00'))
                        data_creazione = generated_datetime.date()
                    except ValueError:
                        Log.update_log(f"Avviso: Formato data non riconosciuto, usando data corrente")

            # Preparare il contenuto testuale
            text_content = embedding_data['text']
            text_length = embedding_data.get('text_length', len(text_content))
            embedding_vector = embedding_data['embedding']

            # Creare o aggiornare il record
            if existing_record:
                # Aggiornare il record esistente
                existing_record.title = title
                existing_record.creation_date = data_creazione
                existing_record.expiration_date = None
                existing_record.text_content = text_content
                existing_record.text_length = text_length
                existing_record.embedding_vector = embedding_vector
                
                Log.update_log(f"Aggiornato contratto esistente con titolo '{title}'")
            else:
                # Creare un nuovo record
                new_record = Contract(
                    title=title,
                    creation_date=data_creazione,
                    expiration_date=None,
                    text_content=text_content,
                    text_length=text_length,
                    embedding_vector=embedding_vector
                )
                session.add(new_record)
                Log.update_log(f"Creato nuovo contratto con titolo '{title}'")

            # Salvare le modifiche
            session.commit()
            Log.update_log(f"Embedding caricato con successo nel database come contratto")
            
            return True

        except Exception as e:
            if session:
                session.rollback()
            Log.update_log(f"Errore durante il caricamento dell'embedding da {embedding_file_path}: {e}")
            raise
        finally:
            if session:
                session.close()

    def load_embeddings_from_directory(self, embeddings_directory, overwrite=False):
        """
        Carica tutti i file di embedding da una directory nel database come contratti.
        
        Args:
            embeddings_directory (str): Directory contenente i file di embedding JSON
            overwrite (bool, optional): Se sovrascrivere record esistenti. Default False.
            
        Returns:
            dict: Statistiche del caricamento (loaded, skipped, errors)
            
        Raises:
            FileNotFoundError: Se la directory non esiste
        """
        if not os.path.exists(embeddings_directory):
            raise FileNotFoundError(f"La directory {embeddings_directory} non esiste")

        # Trovare tutti i file di embedding JSON
        embedding_files = [f for f in os.listdir(embeddings_directory) 
                          if f.lower().endswith('_embedding.json')]

        if not embedding_files:
            Log.update_log(f"Nessun file di embedding trovato nella directory {embeddings_directory}")
            return {"loaded": 0, "skipped": 0, "errors": 0}

        Log.update_log(f"Trovati {len(embedding_files)} file di embedding da caricare...")

        # Contatori per le statistiche
        loaded_count = 0
        skipped_count = 0
        error_count = 0

        # Elaborare ogni file di embedding
        for embedding_file in embedding_files:
            embedding_path = os.path.join(embeddings_directory, embedding_file)
            Log.update_log(f"Caricamento di {embedding_file}...")

            try:
                success = self.load_embedding_from_file(embedding_path, overwrite)
                if success:
                    loaded_count += 1
                else:
                    skipped_count += 1
                    
            except Exception as e:
                Log.update_log(f"Errore nel caricamento di {embedding_file}: {e}")
                error_count += 1

        # Report finale
        Log.update_log(f"\n--- Report caricamento embedding ---")
        Log.update_log(f"Contratti caricati con successo: {loaded_count}")
        Log.update_log(f"Contratti saltati (già esistenti): {skipped_count}")
        Log.update_log(f"File con errori: {error_count}")

        return {
            "loaded": loaded_count,
            "skipped": skipped_count,
            "errors": error_count
        }