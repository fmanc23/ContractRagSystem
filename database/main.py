from sqlalchemy.ext.declarative import declarative_base
from log import Log
from config import config
from retriever import Retriever

# Configurazione del modello database con SQLAlchemy
Base = declarative_base()


if __name__ == '__main__':
    # Inizializza il logger
    Log.initLogger(config['log_config']['log_path'], config['log_config']['ts_format'])
    Log.update_log("Avvio del sistema di retrieval")
    
    # Inizializza il retriever
    retriever = Retriever()
    
    # Aggiorna tutti gli embedding
    retriever.update_all_embeddings()
    
    # Esempio di ricerca per testo
    query = "accordo di riservatezza"
    results = retriever.search_by_text(query)
    
    print(f"Risultati della ricerca per '{query}':")
    for result in results:
        print(f"ID: {result['id']}, Titolo: {result['titolo']}, Similarità: {result['similarita']:.4f}")