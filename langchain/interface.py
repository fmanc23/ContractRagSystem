import streamlit as st
import time
from log import Log
from config import config
from agent_setup import AgentSetup
from chat_history import get_chat_history

# 🧠 Inizializzazione del sistema
def initialize_system():
    """Inizializza l'intero sistema"""
    Log.initLogger(config['log_config']['log_path'], config['log_config']['ts_format'])
    print("✅ Log inizializzato correttamente!")

    agent_setup = AgentSetup()
    if not agent_setup.setup_complete_agent():
        print("❌ Errore nell'inizializzazione del sistema")
        return None

    return agent_setup.get_agent()

# 🤖 Esecuzione della query
def run_query(query: str, agent) -> str:
    """Esegue una query usando l'agente LangChain"""
    if not agent:
        return "❌ Sistema non inizializzato"

    try:
        chat_history = get_chat_history()
        chat_history.add_message("user", query)

        result = agent.invoke({"input": query})
        response = result['output'] if isinstance(result, dict) and 'output' in result else str(result)

        chat_history.add_message("assistant", response)
        return response

    except (KeyError, AttributeError, TypeError) as e:
        error_msg = f"❌ Errore nell'elaborazione della richiesta: {str(e)}"
        get_chat_history().add_message("assistant", error_msg)
        return error_msg

# 📊 Funzioni per la dashboard (implementazioni placeholder)
def get_database_stats():
    """Placeholder per la funzione di statistiche del database"""
    return {'total': 42, 'embedded': 35, 'expired': 7}

def update_embeddings():
    """Placeholder per la funzione di aggiornamento embeddings"""
    return {'successi': 10}

def export_data():
    """Placeholder per la funzione di esportazione dati"""
    st.success("Dati esportati con successo!")

def advanced_search(query, threshold, limit):
    """Placeholder per la funzione di ricerca avanzata"""
    return [
        {"title": "Contratto 1", "similarity": 0.85, "expiry": "2024-12-31", "snippet": "Testo contratto di esempio..."},
        {"title": "Contratto 2", "similarity": 0.78, "expiry": "2023-12-31", "snippet": "Altro testo contrattuale..."}
    ]

def display_search_results(results):
    """Mostra i risultati di ricerca in una tabella"""
    if not results:
        st.warning("Nessun risultato trovato")
        return
    
    for result in results:
        with st.expander(f"📄 {result['title']} (Similarità: {result['similarity']:.2f})"):
            st.write(f"**Scadenza:** {result['expiry']}")
            st.write(result['snippet'])
            st.button("Visualizza Dettagli", key=f"view_{result['title']}")

def create_chat_interface():
    """Crea l'interfaccia di chat migliorata"""
    # Inizializza lo stato dell'agente
    if "agent" not in st.session_state:
        st.session_state.agent = initialize_system()

    # Inizializza la cronologia della chat
    if "messages" not in st.session_state:
        st.session_state.messages = [{"role": "assistant", "content": "Ciao! Come posso aiutarti oggi? 👇"}]

    # Mostra i messaggi della chat
    st.header("💬 Chat con l'Assistente Contratti")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Input dell'utente
    if prompt := st.chat_input("Scrivi la tua domanda..."):
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        # Risposta dell'assistente
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""

            response = run_query(prompt, st.session_state.agent)

            # Gestione errori
            if response.startswith("❌"):
                st.error(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            else:
                # Simulazione della digitazione
                for chunk in response.split():
                    full_response += chunk + " "
                    time.sleep(0.03)
                    message_placeholder.markdown(full_response + "▌")
                message_placeholder.markdown(full_response)
                st.session_state.messages.append({"role": "assistant", "content": full_response})

def create_search_interface():
    """Crea l'interfaccia di ricerca avanzata"""
    st.header("🔍 Ricerca Avanzata")
    
    col1, col2 = st.columns(2)
    
    with col1:
        search_query = st.text_input("Cerca nei contratti:")
        similarity_threshold = st.slider("Soglia similarità", 0.0, 1.0, 0.7)
    
    with col2:
        date_filter = st.date_input("Filtra per data scadenza")
        limit = st.number_input("Numero risultati", 1, 50, 10)
    
    if st.button("🔍 Cerca"):
        if search_query:
            results = advanced_search(search_query, similarity_threshold, limit)
            display_search_results(results)
        else:
            st.warning("Inserisci una query di ricerca")

def main():
    """Applicazione principale con interfaccia semplificata"""
    st.set_page_config(page_title="📝 Sistema Analisi Contratti", layout="wide")
    
    # Sidebar con metriche
    with st.sidebar:
        st.header("📊 Dashboard")
        
        if st.button("🔄 Aggiorna Statistiche"):
            stats = get_database_stats()
            st.metric("Contratti Totali", stats.get('total', 0))
            st.metric("Con Embedding", stats.get('embedded', 0))
            st.metric("Scaduti", stats.get('expired', 0))
        
        st.header("🛠️ Strumenti")
        if st.button("🔄 Aggiorna Embeddings"):
            with st.spinner("Aggiornamento in corso..."):
                result = update_embeddings()
                st.success(f"Aggiornati {result['successi']} contratti")
        
        if st.button("📊 Esporta Dati"):
            export_data()
    
    # Interfaccia principale con tab
    tab1, tab2 = st.tabs(["💬 Chat", "🔍 Ricerca"])
    
    with tab1:
        create_chat_interface()
    
    with tab2:
        create_search_interface()

if __name__ == "__main__":
    main()