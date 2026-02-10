"""
Modulo contenente tutte le funzioni dei tools per l'analisi contratti
"""
import re
import time
from config import config
from connection import DatabaseConnection
from chat_history import get_chat_history
from log import Log

def generate_simple_response(prompt, context_data=None, llm=None):
    """Genera una risposta semplice senza cronologia"""
    if llm is None:
        return "❌ Sistema non disponibile"

    try:
        if context_data:
            full_prompt = f"Domanda: {prompt}\n\nDati: {context_data}\n\nRisposta breve:"
        else:
            full_prompt = f"Domanda: {prompt}\n\nRisposta breve:"

        start_time = time.time()
        response = llm.invoke(full_prompt)
        response_time = time.time() - start_time
        
        Log.update_log(f"Risposta generata in {response_time:.3f}s")
        return response.content
    except Exception as e:
        Log.update_log(f"Errore nella generazione della risposta: {e}")
        return f"❌ Errore nella generazione della risposta: {e}"

class ContractTools:
    """Classe che contiene tutti i tools per l'analisi dei contratti"""

    def __init__(self, retriever=None, llm=None):
        self.retriever = retriever
        self.llm = llm
        self.db = DatabaseConnection(config['database_url']) if config.get('database_url') else None

    def search_contracts_by_text(self, query: str) -> str:
        """Cerca contratti simili al testo fornito con retry automatico"""
        if self.retriever is None:
            return "❌ Sistema di ricerca non disponibile"

        try:
            if not query or not query.strip():
                return "⚠️ Fornisci un testo per la ricerca"

            start_time = time.time()
            search_limit = config.get('retriever_config', {}).get('search_limit', 5)
            results = self.retriever.search_by_text(query.strip(), limit=search_limit)
            search_time = time.time() - start_time

            if not results:
                return f"❌ Nessun contratto trovato per '{query[:30]}'"

            output = f"🔍 Trovati {len(results)} contratti (in {search_time:.2f}s):\n\n"
            for i, result in enumerate(results, 1):
                output += f"{i}. ID: {result.get('id', 'N/A')}\n"
                output += f"   Titolo: {result.get('title', 'N/A')[:50]}...\n"
                output += f"   Similarità: {result.get('similarity', 0):.3f}\n\n"

            return output

        except Exception as e:
            Log.update_log(f"Errore durante la ricerca: {e}")
            return f"❌ Errore durante la ricerca: {str(e)}"

    def search_contracts_with_threshold(self, query: str, threshold: float = 0.7) -> str:
        """Cerca contratti con soglia di similarità minima"""
        if self.retriever is None:
            return "❌ Sistema di ricerca non disponibile"

        try:
            if not query or not query.strip():
                return "⚠️ Fornisci un testo per la ricerca"

            results = self.retriever.search_by_similarity_threshold(
                query.strip(), threshold=threshold, limit=10)

            if not results:
                return f"❌ Nessun contratto trovato con similarità >= {threshold}"

            output = f"🔍 Trovati {len(results)} contratti (soglia: {threshold}):\n\n"
            for i, result in enumerate(results, 1):
                output += f"{i}. ID: {result.get('id', 'N/A')}\n"
                output += f"   Titolo: {result.get('title', 'N/A')[:50]}...\n"
                output += f"   Similarità: {result.get('similarity', 0):.3f}\n\n"

            return output

        except Exception as e:
            Log.update_log(f"Errore ricerca con soglia: {e}")
            return f"❌ Errore ricerca con soglia: {str(e)}"

    def check_database_status(self, query: str) -> str:
        """Controllo database e statistiche avanzate"""
        if self.retriever is None:
            return "❌ Sistema non disponibile"

        try:
            start_time = time.time()
            
            # Verifica connessione base
            is_connected = self.retriever.check_db_connection()
            if not is_connected:
                return "❌ Database non collegato"

            # Ottieni statistiche complete
            stats = self.retriever.get_embedding_statistics()
            pool_status = stats.get('pool_status', {})
            
            check_time = time.time() - start_time

            return (
                f"📊 DATABASE STATUS (verifica in {check_time:.2f}s)\n\n"
                f"Connessione: ✅ Attiva\n"
                f"Contratti totali: {stats.get('totali', 0)}\n"
                f"Con embeddings: {stats.get('con_embedding', 0)}\n"
                f"Copertura: {stats.get('copertura', 0):.1f}%\n\n"
                f"🔗 POOL CONNESSIONI:\n"
                f"Dimensione: {pool_status.get('size', 'N/A')}\n"
                f"Attive: {pool_status.get('checked_out', 'N/A')}\n"
                f"Disponibili: {pool_status.get('checked_in', 'N/A')}\n"
                f"Overflow: {pool_status.get('overflow', 'N/A')}"
            )

        except Exception as e:
            Log.update_log(f"Errore controllo database: {e}")
            return f"❌ Errore database: {str(e)}"

    def update_embeddings(self, query: str) -> str:
        """Aggiornamento embeddings con processamento ottimizzato"""
        if self.retriever is None:
            return "❌ Sistema non disponibile"

        try:
            start_time = time.time()
            
            # Mostra contratti senza embeddings prima dell'aggiornamento
            missing_contracts = self.retriever.get_contracts_without_embeddings()
            missing_count = len(missing_contracts)
            
            if missing_count == 0:
                return "✅ Tutti i contratti hanno già gli embeddings"

            Log.update_log(f"Avvio aggiornamento per {missing_count} contratti mancanti")
            
            stats = self.retriever.update_all_embeddings()
            update_time = time.time() - start_time
            
            return (
                f"🔄 AGGIORNAMENTO EMBEDDINGS (in {update_time:.1f}s)\n\n"
                f"Contratti processati: {stats.get('totali', 0)}\n"
                f"Successi: {stats.get('successi', 0)}\n"
                f"Fallimenti: {stats.get('fallimenti', 0)}\n"
                f"Tasso successo: {(stats.get('successi', 0) / max(stats.get('totali', 1), 1) * 100):.1f}%"
            )

        except Exception as e:
            Log.update_log(f"Errore aggiornamento embeddings: {e}")
            return f"❌ Errore aggiornamento: {str(e)}"

    def summarize_contract(self, query: str) -> str:
        """Riassume un contratto con retry automatico"""
        if self.retriever is None:
            return "❌ Sistema non disponibile"

        try:
            # Estrai ID dal query
            contract_id_match = re.search(r'\b(\d+)\b', query)
            if not contract_id_match:
                return "⚠️ Inserisci un ID contratto valido (es: 123)"

            contract_id = int(contract_id_match.group(1))
            
            start_time = time.time()
            summary_data = self.retriever.summarize_contract(contract_id)
            summary_time = time.time() - start_time

            if not summary_data:
                return f"❌ Contratto ID {contract_id} non trovato"

            return (
                f"📄 RIASSUNTO CONTRATTO {contract_id} (in {summary_time:.2f}s)\n\n"
                f"Titolo: {summary_data.get('title', 'N/A')}\n\n"
                f"Riassunto:\n{summary_data.get('riassunto', 'Non disponibile')}"
            )

        except Exception as e:
            Log.update_log(f"Errore riassunto contratto: {e}")
            return f"❌ Errore riassunto: {str(e)}"

    def execute_safe_sql_query(self, query: str) -> str:
        """Esegue query SQL di sola lettura con retry automatico"""
        if self.db is None:
            return "❌ Database non disponibile"

        try:
            # Pulizia del query
            query = query.strip()
            
            # Rimuove backticks se presenti
            if query.startswith('`') and query.endswith('`'):
                query = query[1:-1]
            
            # Rimuove eventuali caratteri di escape o markdown
            query = query.replace('`', '').strip()
            
            # Se la query contiene "e" o "AND" multipli, prendi solo la prima parte
            if ' e ' in query.lower():
                query = query.split(' e ')[0].strip()
            
            # Controlli di sicurezza
            forbidden_keywords = ["insert", "update", "delete", "drop", "alter", "create", "truncate", "exec", "execute"]
            query_lower = query.lower()

            for keyword in forbidden_keywords:
                if keyword in query_lower:
                    return f"❌ Operazione '{keyword}' non permessa. Solo query SELECT sono consentite."

            # Verifica che la query inizi con SELECT
            if not query_lower.startswith("select"):
                return f"❌ Query deve iniziare con SELECT. Query ricevuta: '{query}'"

            # Esegue la query con retry automatico
            start_time = time.time()
            results = self.db.execute_with_retry(query)
            query_time = time.time() - start_time

            if not results:
                return f"⚠️ Nessun risultato trovato per la query (in {query_time:.2f}s)"

            # Limita i risultati per evitare output troppo lunghi
            max_results = 20
            total_results = len(results)
            if total_results > max_results:
                results = results[:max_results]
                truncated_msg = f"\n⚠️ Mostrati solo i primi {max_results} risultati di {total_results} totali"
            else:
                truncated_msg = ""

            # Formattazione output
            output = f"📋 RISULTATI QUERY ({total_results} record, {query_time:.2f}s):\n\n"
            
            # Mostra i dati
            for i, row in enumerate(results, 1):
                if isinstance(row, (list, tuple)):
                    row_str = " | ".join(str(col) for col in row)
                else:
                    row_str = str(row)
                
                # Tronca le righe troppo lunghe
                if len(row_str) > 200:
                    row_str = row_str[:200] + "..."
                
                output += f"{i}. {row_str}\n"

            output += truncated_msg
            return output

        except Exception as e:
            Log.update_log(f"Errore esecuzione query SQL: {e}")
            return f"❌ Errore nell'esecuzione della query SQL: {str(e)}"

    def get_contracts_without_embeddings(self, query: str) -> str:
        """Mostra i contratti senza embeddings"""
        if self.retriever is None:
            return "❌ Sistema non disponibile"

        try:
            contracts = self.retriever.get_contracts_without_embeddings()
            
            if not contracts:
                return "✅ Tutti i contratti hanno gli embeddings"

            output = f"📋 CONTRATTI SENZA EMBEDDINGS ({len(contracts)}):\n\n"
            for i, contract in enumerate(contracts, 1):
                title = contract.get('title', 'N/A')[:50]
                output += f"{i}. ID: {contract.get('id')} - {title}...\n"

            return output

        except Exception as e:
            Log.update_log(f"Errore recupero contratti senza embeddings: {e}")
            return f"❌ Errore: {str(e)}"

    def cleanup_resources(self):
        """Pulizia delle risorse"""
        try:
            if self.db:
                self.db.close_all_connections()
            if self.retriever:
                self.retriever.cleanup_resources()
            Log.update_log("Risorse ContractTools pulite")
        except Exception as e:
            Log.update_log(f"Errore pulizia risorse: {e}")

class ChatHistoryTools:
    """Classe che contiene tutti i tools per la gestione della cronologia"""

    def __init__(self):
        self.chat_history = get_chat_history()

    def show_chat_history(self, query: str) -> str:
        """Mostra la cronologia della chat"""
        try:
            if self.chat_history.get_message_count() == 0:
                return "📝 Cronologia vuota"

            output = "📝 CRONOLOGIA CHAT\n\n"
            recent_messages = self.chat_history.get_recent_messages(5)

            for i, msg in enumerate(recent_messages, 1):
                timestamp = msg.timestamp.strftime("%H:%M")
                role = "👤" if msg.role == "user" else "🤖"
                content = msg.content[:50] + "..." if len(msg.content) > 50 else msg.content
                output += f"{i}. {role} [{timestamp}] {content}\n"

            return output
        except Exception as e:
            Log.update_log(f"Errore visualizzazione cronologia: {e}")
            return f"❌ Errore cronologia: {str(e)}"

    def clear_chat_history(self, query: str) -> str:
        """Cancella la cronologia della chat"""
        try:
            message_count = self.chat_history.clear_history()
            return f"✅ Cronologia cancellata ({message_count} messaggi)"
        except Exception as e:
            Log.update_log(f"Errore cancellazione cronologia: {e}")
            return f"❌ Errore cancellazione: {str(e)}"

    def export_chat_history(self, query: str) -> str:
        """Esporta la cronologia in formato JSON"""
        try:
            json_export = self.chat_history.export_to_json()
            message_count = self.chat_history.get_message_count()
            return f"📁 Cronologia esportata ({message_count} messaggi)\n\nJSON: {json_export[:200]}..."
        except Exception as e:
            Log.update_log(f"Errore esportazione cronologia: {e}")
            return f"❌ Errore esportazione: {e}"

    def chat_history_stats(self, query: str) -> str:
        """Mostra statistiche della cronologia"""
        try:
            stats = self.chat_history.get_summary_stats()
            return (
                f"📊 STATISTICHE CRONOLOGIA\n\n"
                f"Messaggi totali: {stats['total_messages']}\n"
                f"Messaggi utente: {stats['user_messages']}\n"
                f"Messaggi assistente: {stats['assistant_messages']}\n"
                f"Session: {stats['session_id'][:8]}..."
            )
        except Exception as e:
            Log.update_log(f"Errore statistiche cronologia: {e}")
            return f"❌ Errore statistiche: {str(e)}"