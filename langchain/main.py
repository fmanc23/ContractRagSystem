from log import Log
from config import get_validated_config
from agent_setup import AgentSetup
from chat_history import get_chat_history

def initialize_system():
    """Inizializza tutto il sistema con validazione configurazione"""
    try:
        # Ottieni e valida la configurazione
        config = get_validated_config()
        Log.update_log("Configurazione validata con successo")

        # Inizializza il logger con la configurazione validata
        Log.initLogger(config['log_config']['log_path'], config['log_config']['ts_format'])
        Log.update_log("Sistema di logging inizializzato correttamente")
        print("✅ Log inizializzato correttamente!")

        # Setup dell'agente con configurazione validata
        Log.update_log("Inizio inizializzazione agente")
        agent_setup = AgentSetup(config)  # Passa la configurazione validata

        if not agent_setup.setup_complete_agent():
            Log.update_log("Errore nell'inizializzazione del sistema", "ERROR")
            print("❌ Errore nell'inizializzazione del sistema")
            return None, None

        Log.update_log("Agente inizializzato con successo")
        return agent_setup.get_agent(), config

    except ValueError as e:
        # Errore di validazione configurazione
        error_msg = f"Errore di configurazione: {str(e)}"
        print(f"❌ {error_msg}")
        if hasattr(Log, '_logger') and Log._logger:
            Log.update_log(error_msg, "ERROR")
        return None, None

    except Exception as e:
        error_msg = f"Errore critico durante l'inizializzazione: {str(e)}"
        print(f"❌ {error_msg}")
        if hasattr(Log, '_logger') and Log._logger:
            Log.update_log(error_msg, "ERROR")
        return None, None

def run_query(query: str, agent, config) -> str:
    """Esegue una query usando l'agente LangChain"""
    if not agent:
        error_msg = "Sistema non inizializzato"
        Log.update_log(error_msg, "ERROR")
        return f"❌ {error_msg}"

    try:
        Log.update_log(f"Elaborazione query: {query}")

        # Ottieni l'istanza della cronologia
        chat_history = get_chat_history()

        # Aggiungi la query dell'utente alla cronologia
        chat_history.add_message("user", query)

        # Controlla timeout dalla configurazione
        max_time = config.get('agent_config', {}).get('max_execution_time', 180)
        Log.update_log(f"Timeout configurato: {max_time} secondi")

        # Esegui la query
        result = agent.invoke({"input": query})
        response = result['output'] if isinstance(result, dict) and 'output' in result else str(result)

        # Aggiungi la risposta alla cronologia
        chat_history.add_message("assistant", response)

        Log.update_log(f"Query elaborata con successo. Lunghezza risposta: {len(response)} caratteri")
        return response

    except (KeyError, AttributeError, TypeError) as e:
        error_msg = f"Errore nell'elaborazione della richiesta: {str(e)}"
        Log.update_log(error_msg, "ERROR")
        get_chat_history().add_message("assistant", f"❌ {error_msg}")
        return f"❌ {error_msg}"
    except Exception as e:
        error_msg = f"Errore imprevisto: {str(e)}"
        Log.update_log(error_msg, "ERROR")
        return f"❌ {error_msg}"

def print_config_info(config):
    """Stampa informazioni sulla configurazione attiva"""
    print("\n📋 CONFIGURAZIONE ATTIVA:")
    print(f"   🗄️  Database: {config['database_url']}")
    print(f"   🤖 Modello: {config['ollama_config']['model']}")
    print(f"   🌐 Ollama URL: {config['ollama_config']['base_url']}")
    print(f"   📝 Log Path: {config['log_config']['log_path']}")
    print(f"   🔄 Max Iterations: {config['agent_config']['max_iterations']}")
    print(f"   ⏱️  Max Execution Time: {config['agent_config']['max_execution_time']}s")

def main():
    """Funzione principale"""
    print("🚀 Avvio sistema di analisi contratti...")

    # Inizializza il sistema con validazione
    agent, config = initialize_system()

    if not agent or not config:
        print("❌ Impossibile avviare il sistema - configurazione non valida")
        return

    Log.update_log("Sistema avviato con successo")
    print("✅ Sistema pronto!")

    # Mostra informazioni configurazione
    print_config_info(config)

    test_queries = [
        'quanti contratti ci sono nel database?',
        'quali sono i contratti che hanno scadenza più vicina alla data di oggi?',
        'dal documento 12, dimmi quali sono le condizioni contrattuali per i lavoratori con età minore di 35 anni'
    ]

    Log.update_log(f"Inizio elaborazione di {len(test_queries)} query di test")

    for i, query in enumerate(test_queries, 1): 
        print(f"\n{'='*80}")
        print(f"🔍 QUERY {i}/{len(test_queries)}: {query}")
        print(f"{'='*80}")

        try:
            response = run_query(query, agent, config)
            print(f"\n✅ RISPOSTA:\n{response}")
        except Exception as e:
            error_msg = f"Errore durante l'esecuzione della query {i}: {e}"
            Log.update_log(error_msg, "ERROR")
            print(f"❌ ERRORE: {e}")
        print("\n" + "="*80)

    Log.update_log("Elaborazione query di test completata")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        if hasattr(Log, '_logger') and Log._logger:
            Log.update_log("Interruzione da parte dell'utente", "WARNING")
        print("\n🛑 Processo interrotto dall'utente")
    except Exception as e:
        if hasattr(Log, '_logger') and Log._logger:
            Log.update_log(f"Errore fatale nell'applicazione: {str(e)}", "ERROR")
        print(f"❌ Errore fatale: {e}")
    finally:
        if hasattr(Log, '_logger') and Log._logger:
            Log.update_log("Applicazione terminata")