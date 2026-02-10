import ollama
from sqlalchemy.exc import SQLAlchemyError, NoResultFound
from log import Log
from config import config
from models import Contratto
from connection import DatabaseConnection

class Retriever:
    """
    Classe per gestire il retrieval dei contratti utilizzando embedding vettoriali.
    Supporta la ricerca per similarità utilizzando pgvector.
    """

    def __init__(self):
        """Inizializza il retriever configurando la connessione al database."""
        try:
            # Inizializza la connessione al database
            self.db = DatabaseConnection(config['database_url'])
            Log.update_log("Retriever inizializzato con successo")
        except Exception as e:
            Log.update_log(f"Errore durante l'inizializzazione del retriever: {e}")
            raise

    def check_db_connection(self):
        """
        Verifica la connessione al database e controlla se ci sono contratti disponibili.
        
        Returns:
            bool: True se la connessione è valida e ci sono contratti, False altrimenti
        """
        is_connected, count = self.db.check_connection(Contratto)

        if not is_connected:
            Log.update_log("Impossibile connettersi al database")
            return False

        if count == 0:
            Log.update_log("Database vuoto: nessun contratto trovato")
            return False

        return True

    def save_embedding(self, contratto_id, embedding):
        """
        Salva un embedding generato per un contratto specifico nel database.
        
        Args:
            contratto_id (int): ID del contratto nel database
            embedding (list): Lista di valori dell'embedding vettoriale
            
        Returns:
            bool: True se l'operazione è riuscita, altrimenti False
        """
        session = None
        try:
            # Verifica che l'embedding non sia None o vuoto
            if not embedding:
                Log.update_log("Impossibile salvare l'embedding: l'embedding è vuoto o None")
                return False

            session = self.db.get_session()

            # Verifica che il contratto esista
            contratto = session.query(Contratto).filter(Contratto.id == contratto_id).first()
            if not contratto:
                Log.update_log(f"Contratto con ID {contratto_id} non trovato")
                return False

            # Aggiorna l'embedding direttamente
            contratto.embedding = embedding
            session.commit()

            Log.update_log(f"Embedding salvato con successo per il contratto {contratto_id}")
            return True
        except SQLAlchemyError as e:
            Log.update_log(f"Errore SQLAlchemy durante il salvataggio dell'embedding: {e}")
            if session:
                session.rollback()
            return False
        except Exception as e:
            Log.update_log(f"Errore imprevisto durante il salvataggio dell'embedding: {e}")
            if session:
                session.rollback()
            return False
        finally:
            if session:
                session.close()

    def update_all_embeddings(self):
        """
        Aggiorna gli embedding per tutti i contratti nel database.
        
        Returns:
            dict: Dizionario con le statistiche dell'aggiornamento 
                 (totale, successi, fallimenti, ignorati)
        """
        session = None
        stats = {
            "totale": 0,
            "successi": 0,
            "fallimenti": 0,
            "ignorati": 0
        }

        try:
            # Verifica la connessione al database
            if not self.check_db_connection():
                Log.update_log("Impossibile aggiornare gli embedding: database non disponibile o vuoto")
                return stats

            session = self.db.get_session()

            # Recupera tutti i contratti
            contratti = session.query(Contratto).all()
            stats["totale"] = len(contratti)

            if stats["totale"] == 0:
                Log.update_log("Nessun contratto trovato nel database. Niente da aggiornare.")
                return stats

            Log.update_log(f"Avvio aggiornamento embedding per {stats['totale']} contratti")

            for contratto in contratti:
                try:
                    # Verifica che il contratto abbia un contenuto valido
                    if not contratto.titolo and not contratto.clausole and not contratto.parti_coinvolte:
                        Log.update_log(f"Contratto {contratto.id} ignorato: nessun contenuto testuale valido")
                        stats["ignorati"] += 1
                        continue

                    # Genera l'embedding per il testo del contratto
                    testo = f"{contratto.titolo or ''} {contratto.clausole or ''} {contratto.parti_coinvolte or ''}"
                    testo = testo.strip()

                    if not testo:
                        Log.update_log(f"Contratto {contratto.id} ignorato: testo vuoto dopo il preprocessamento")
                        stats["ignorati"] += 1
                        continue

                    # Generazione dell'embedding con gestione degli errori
                    try:
                        output = ollama.embeddings(model='nomic-embed-text', prompt=testo)
                        embedding = output.get('embedding')

                        if not embedding:
                            Log.update_log(f"Impossibile generare embedding per il contratto {contratto.id}: risposta vuota dal modello")
                            stats["fallimenti"] += 1
                            continue

                    except Exception as e:
                        Log.update_log(f"Errore durante la generazione dell'embedding per il contratto {contratto.id}: {e}")
                        stats["fallimenti"] += 1
                        continue

                    # Salva l'embedding
                    contratto.embedding = embedding
                    stats["successi"] += 1
                    Log.update_log(f"Embedding generato con successo per il contratto {contratto.id}")

                except Exception as e:
                    Log.update_log(f"Errore durante l'elaborazione del contratto {contratto.id}: {e}")
                    stats["fallimenti"] += 1

            # Commit solo se ci sono stati aggiornamenti di successo
            if stats["successi"] > 0:
                session.commit()
                Log.update_log(f"Commit completato: {stats['successi']} embedding aggiornati con successo")
            else:
                Log.update_log("Nessun embedding è stato aggiornato con successo. Nessun commit eseguito.")

            Log.update_log(f"Riepilogo aggiornamento: {stats['totale']} totali, {stats['successi']} successi, " +
                          f"{stats['fallimenti']} fallimenti, {stats['ignorati']} ignorati")
            return stats

        except SQLAlchemyError as e:
            Log.update_log(f"Errore SQLAlchemy durante l'aggiornamento degli embedding: {e}")
            if session:
                session.rollback()
            return stats
        except Exception as e:
            Log.update_log(f"Errore imprevisto durante l'aggiornamento degli embedding: {e}")
            if session:
                session.rollback()
            return stats
        finally:
            if session:
                session.close()

    def search_by_text(self, query_text, limit=5):
        """
        Cerca contratti simili al testo della query.
        
        Args:
            query_text (str): Testo della query di ricerca
            limit (int): Numero massimo di risultati da restituire
            
        Returns:
            list: Lista di contratti con i loro punteggi di similarità
        """
        try:
            # Verifica che la query non sia vuota
            if not query_text or not query_text.strip():
                Log.update_log("Impossibile eseguire la ricerca: query di testo vuota")
                return []

            # Verifica la connessione al database
            if not self.check_db_connection():
                Log.update_log("Impossibile eseguire la ricerca: database non disponibile")
                return []

            # Genera l'embedding per il testo della query
            try:
                output = ollama.embeddings(model='nomic-embed-text', prompt=query_text)
                query_embedding = output.get('embedding')

                if not query_embedding:
                    Log.update_log("Impossibile generare embedding per la query: risposta vuota dal modello")
                    return []
            except Exception as e:
                Log.update_log(f"Errore durante la generazione dell'embedding per la query: {e}")
                return []

            # Verifica se ci sono vettori nel database
            result = self.db.execute_vector_query("SELECT COUNT(*) FROM contratto WHERE embedding IS NOT NULL;")
            
            if not result or result[0][0] == 0:
                Log.update_log("Nessun embedding trovato nel database per la ricerca")
                return []

            # Esegui la ricerca per similarità utilizzando l'operatore di distanza coseno
            results = self.db.execute_vector_query("""
                SELECT id, titolo, 1 - (embedding <=> %s::vector) as similarity
                FROM contratto
                WHERE embedding IS NOT NULL
                ORDER BY similarity DESC
                LIMIT %s;
            """, (query_embedding, limit))

            if not results:
                Log.update_log(f"Nessun risultato trovato per la query '{query_text}'")
                return []

            # Formatta i risultati
            formatted_results = []
            for result in results:
                contract_id, title, similarity = result
                formatted_results.append({
                    'id': contract_id,
                    'titolo': title,
                    'similarita': similarity
                })

            Log.update_log(f"Trovati {len(formatted_results)} contratti simili a '{query_text}'")
            return formatted_results
        except Exception as e:
            Log.update_log(f"Errore imprevisto durante la ricerca per testo: {e}")
            return []

    def search_similar_contracts(self, contract_id, limit=5):
        """
        Trova contratti simili a un contratto specifico nel database.
        
        Args:
            contract_id (int): ID del contratto di riferimento
            limit (int): Numero massimo di risultati da restituire
            
        Returns:
            list: Lista di contratti simili con punteggi di similarità
        """
        session = None
        try:
            # Verifica che l'ID sia valido
            if not contract_id or not isinstance(contract_id, int) or contract_id <= 0:
                Log.update_log(f"ID contratto non valido: {contract_id}")
                return []

            # Verifica la connessione al database
            if not self.check_db_connection():
                Log.update_log("Impossibile eseguire la ricerca: database non disponibile")
                return []

            session = self.db.get_session()

            # Recupera il contratto di riferimento
            try:
                contract = session.query(Contratto).filter(Contratto.id == contract_id).first()
                if not contract:
                    Log.update_log(f"Contratto con ID {contract_id} non trovato")
                    return []

                if not contract.embedding:
                    Log.update_log(f"Contratto con ID {contract_id} non ha un embedding")
                    return []
            except NoResultFound:
                Log.update_log(f"Contratto con ID {contract_id} non trovato")
                return []
            except Exception as e:
                Log.update_log(f"Errore durante il recupero del contratto {contract_id}: {e}")
                return []

            # Verifica se ci sono abbastanza contratti per la ricerca
            result = self.db.execute_vector_query(
                "SELECT COUNT(*) FROM contratto WHERE id != %s AND embedding IS NOT NULL;", 
                (contract_id,)
            )

            if not result or result[0][0] == 0:
                Log.update_log(f"Nessun altro contratto con embedding trovato oltre a {contract_id}")
                return []

            # Esegui la ricerca per similarità escludendo il contratto di riferimento
            results = self.db.execute_vector_query("""
                SELECT id, titolo, 1 - (embedding <=> %s::vector) as similarity
                FROM contratto
                WHERE id != %s AND embedding IS NOT NULL
                ORDER BY similarity DESC
                LIMIT %s;
            """, (contract.embedding, contract_id, limit))

            if not results:
                Log.update_log(f"Nessun contratto simile trovato per il contratto {contract_id}")
                return []

            # Formatta i risultati
            formatted_results = []
            for result in results:
                similar_id, title, similarity = result
                formatted_results.append({
                    'id': similar_id,
                    'titolo': title,
                    'similarita': similarity
                })

            Log.update_log(f"Trovati {len(formatted_results)} contratti simili al contratto {contract_id}")
            return formatted_results
        except SQLAlchemyError as e:
            Log.update_log(f"Errore SQLAlchemy durante la ricerca di contratti simili: {e}")
            return []
        except Exception as e:
            Log.update_log(f"Errore imprevisto durante la ricerca di contratti simili: {e}")
            return []
        finally:
            if session:
                session.close()