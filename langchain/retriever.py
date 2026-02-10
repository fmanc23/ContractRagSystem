from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import ollama
import time
from log import Log
from config import config
from models import Contract
from connection import DatabaseConnection

class Retriever:
    """
    Classe per il retrieval dei contratti con embedding vettoriali.
    """

    def __init__(self):
        try:
            self.db = DatabaseConnection(config['database_url'])
            self.embedding_model = 'nomic-embed-text'
            self.summary_model = config['ollama_config']['model']
            self.max_workers = config.get('retriever_config', {}).get('max_workers', 4)
            self.batch_size = config.get('retriever_config', {}).get('batch_size', 50)
            Log.update_log("Retriever inizializzato correttamente")
        except Exception as e:
            Log.update_log(f"Errore inizializzazione Retriever: {e}")
            raise

    @contextmanager
    def _db_session(self):
        """Gestore contestuale che usa la nuova connection con retry."""
        with self.db.get_session() as session:
            yield session

    @lru_cache(maxsize=200)
    def _get_embedding(self, text: str):
        """Genera o recupera dalla cache l'embedding per un testo."""
        try:
            start_time = time.time()
            output = ollama.embeddings(model=self.embedding_model, prompt=text)
            embedding_time = time.time() - start_time
            
            Log.update_log(f"Embedding generato in {embedding_time:.3f}s")
            return output.get('embedding')
        except Exception as e:
            Log.update_log(f"Errore generazione embedding: {e}")
            return None

    def check_db_connection(self):
        """Verifica rapida della connessione al database con retry automatico."""
        try:
            is_connected, count = self.db.check_connection(Contract)
            if is_connected:
                Log.update_log(f"Connessione verificata: {count} contratti")
                
                # Mostra anche lo stato del pool
                pool_status = self.db.get_pool_status()
                Log.update_log(f"Pool status: {pool_status}")
            
            return is_connected
        except Exception as e:
            Log.update_log(f"Errore verifica connessione: {e}")
            return False

    def _process_single_contract(self, contract):
        """Elabora un singolo contratto per l'aggiornamento batch."""
        try:
            testo = f"{contract.title or ''} {contract.text_content or ''}".strip()
            if not testo:
                return (contract.id, None, "empty_content")

            embedding = self._get_embedding(testo)
            if not embedding:
                return (contract.id, None, "embedding_failed")

            return (contract.id, embedding, "success")
        except Exception as e:
            Log.update_log(f"Errore elaborazione contratto {contract.id}: {e}")
            return (contract.id, None, "error")

    def _process_contracts_batch(self, contracts_batch):
        """Elabora un batch di contratti in parallelo."""
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            return list(executor.map(self._process_single_contract, contracts_batch))

    def update_all_embeddings(self):
        """Aggiornamento batch degli embedding con processamento ottimizzato."""
        stats = {"totali": 0, "successi": 0, "fallimenti": 0}
        
        if not self.check_db_connection():
            return stats

        try:
            with self._db_session() as session:
                # Conta i contratti totali
                total_count = session.query(Contract).count()
                stats["totali"] = total_count

                if total_count == 0:
                    return stats

                Log.update_log(f"Avvio aggiornamento per {total_count} contratti")

                # Processa in batch per evitare memory issues
                offset = 0
                while offset < total_count:
                    batch = session.query(Contract).offset(offset).limit(self.batch_size).all()
                    if not batch:
                        break

                    Log.update_log(f"Processando batch {offset}-{offset + len(batch)}")
                    
                    # Processa il batch
                    results = self._process_contracts_batch(batch)

                    # Aggiorna i risultati
                    updates = []
                    for contract_id, embedding, status in results:
                        if status == "success" and embedding:
                            updates.append({"id": contract_id, "embedding_vector": embedding})
                            stats["successi"] += 1
                        else:
                            stats["fallimenti"] += 1
                            Log.update_log(f"Contratto {contract_id} non aggiornato: {status}")

                    # Batch update
                    if updates:
                        session.bulk_update_mappings(Contract, updates)
                        session.commit()
                        Log.update_log(f"Batch aggiornato: {len(updates)} embeddings")

                    offset += self.batch_size

                Log.update_log(f"Aggiornamento completato: {stats['successi']} successi, {stats['fallimenti']} fallimenti")

        except Exception as e:
            Log.update_log(f"Errore durante aggiornamento embeddings: {e}")
            stats["fallimenti"] = stats["totali"] - stats["successi"]

        return stats

    def search_by_text(self, query_text, limit=5):
        """Ricerca semantica per testo con retry automatico."""
        if not query_text or not self.check_db_connection():
            return []

        try:
            start_time = time.time()
            query_embedding = self._get_embedding(query_text.strip())
            if not query_embedding:
                return []

            results = self.db.execute_with_retry("""
                SELECT id, title, 1 - (embedding_vector <=> %s::vector) as similarity
                FROM contracts
                WHERE embedding_vector IS NOT NULL
                ORDER BY similarity DESC
                LIMIT %s;
            """, (query_embedding, limit))

            search_time = time.time() - start_time
            Log.update_log(f"Ricerca completata in {search_time:.3f}s")

            return [{
                'id': r[0],
                'title': r[1],
                'similarity': float(r[2])
            } for r in results] if results else []

        except Exception as e:
            Log.update_log(f"Errore ricerca testuale: {e}")
            return []

    def search_by_similarity_threshold(self, query_text, threshold=0.5, limit=10):
        """Ricerca con soglia di similarità minima."""
        if not query_text or not self.check_db_connection():
            return []

        try:
            query_embedding = self._get_embedding(query_text.strip())
            if not query_embedding:
                return []

            results = self.db.execute_with_retry("""
                SELECT id, title, 1 - (embedding_vector <=> %s::vector) as similarity
                FROM contracts
                WHERE embedding_vector IS NOT NULL
                AND 1 - (embedding_vector <=> %s::vector) >= %s
                ORDER BY similarity DESC
                LIMIT %s;
            """, (query_embedding, query_embedding, threshold, limit))

            return [{
                'id': r[0],
                'title': r[1],
                'similarity': float(r[2])
            } for r in results] if results else []

        except Exception as e:
            Log.update_log(f"Errore ricerca con soglia: {e}")
            return []

    def summarize_contract(self, contract_id):
        """Genera un riassunto del contratto con retry automatico."""
        try:
            with self._db_session() as session:
                contract = session.query(Contract).get(contract_id)
                if not contract:
                    return None

                # usa solo titolo se il contenuto è troppo lungo
                content = contract.text_content or ''
                if len(content) > 2000:
                    content = content[:2000] + "..."

                prompt = f"""
                Genera un riassunto professionale del contratto:
                Titolo: {contract.title or 'Nessun titolo'}
                Contenuto: {content}
                
                Riassunto conciso (max 150 parole):
                """

                output = ollama.generate(
                    model=self.summary_model,
                    prompt=prompt,
                    options={
                        'temperature': 0.1,
                        'num_predict': 150,
                        'top_k': 40,
                        'top_p': 0.9
                    }
                )

                return {
                    'id': contract.id,
                    'title': contract.title,
                    'riassunto': output.get('response', '').strip()
                }

        except Exception as e:
            Log.update_log(f"Errore generazione riassunto: {e}")
            return None

    def get_contract_embedding_directly(self, contract_id):
        """Recupera direttamente l'embedding di un contratto con retry."""
        try:
            result = self.db.execute_with_retry(
                "SELECT embedding_vector FROM contracts WHERE id = %s;",
                (contract_id,))
            return result[0][0] if result else None
        except Exception as e:
            Log.update_log(f"Errore recupero embedding: {e}")
            return None

    def get_contracts_without_embeddings(self):
        """Restituisce i contratti senza embeddings."""
        try:
            result = self.db.execute_with_retry(
                "SELECT id, title FROM contracts WHERE embedding_vector IS NULL LIMIT 100;")
            return [{'id': r[0], 'title': r[1]} for r in result] if result else []
        except Exception as e:
            Log.update_log(f"Errore recupero contratti senza embeddings: {e}")
            return []

    def get_embedding_statistics(self):
        """Restituisce statistiche sugli embeddings."""
        try:
            stats = {}
            
            # Contratti totali
            total_result = self.db.execute_with_retry("SELECT COUNT(*) FROM contracts;")
            stats['totali'] = total_result[0][0] if total_result else 0
            
            # Contratti con embedding
            embedded_result = self.db.execute_with_retry(
                "SELECT COUNT(*) FROM contracts WHERE embedding_vector IS NOT NULL;")
            stats['con_embedding'] = embedded_result[0][0] if embedded_result else 0
            
            # Percentuale di copertura
            if stats['totali'] > 0:
                stats['copertura'] = (stats['con_embedding'] / stats['totali']) * 100
            else:
                stats['copertura'] = 0
            
            # Stato del pool
            stats['pool_status'] = self.db.get_pool_status()
            
            return stats
        except Exception as e:
            Log.update_log(f"Errore recupero statistiche: {e}")
            return {}

    def cleanup_resources(self):
        """Pulizia delle risorse."""
        try:
            # Pulisce la cache degli embeddings
            self._get_embedding.cache_clear()
            
            # Chiude le connessioni database
            self.db.close_all_connections()
            
            Log.update_log("Risorse Retriever pulite")
        except Exception as e:
            Log.update_log(f"Errore pulizia risorse: {e}")

    def __enter__(self):
        """Supporto per context manager."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Pulizia automatica all'uscita."""
        self.cleanup_resources()