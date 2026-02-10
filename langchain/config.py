import os
from typing import Dict, Any

def validate_config(config: Dict[str, Any]) -> bool:
    """Valida la configurazione"""
    required_keys = [
        'database_url',
        'ollama_config.model',
        'ollama_config.base_url',
        'log_config.log_path',
        'log_config.ts_format'
    ]
    
    for key in required_keys:
        if '.' in key:
            # Gestione chiavi annidate
            parts = key.split('.')
            current = config
            for part in parts:
                if part not in current:
                    raise ValueError(f"Chiave mancante: {key}")
                current = current[part]
        else:
            if key not in config:
                raise ValueError(f"Chiave mancante: {key}")
    
    # Validazioni specifiche
    if not os.path.exists(config['log_config']['log_path']):
        try:
            os.makedirs(config['log_config']['log_path'], exist_ok=True)
        except Exception as e:
            raise ValueError(f"Impossibile creare directory log: {e}")
    
    # Valida parametri numerici
    if config['ollama_config']['temperature'] < 0 or config['ollama_config']['temperature'] > 2:
        raise ValueError("Temperature deve essere tra 0 e 2")
    
    if config['agent_config']['max_iterations'] <= 0:
        raise ValueError("max_iterations deve essere maggiore di 0")
    
    return True

def get_validated_config():
    """Restituisce configurazione validata"""
    # Crea una copia della configurazione base
    validated_config = config.copy()
    
    # Controlla variabili ambiente e sovrascrive se presenti
    db_url = os.getenv('DATABASE_URL')
    if db_url:
        validated_config['database_url'] = db_url
        
    ollama_url = os.getenv('OLLAMA_URL')
    if ollama_url:
        validated_config['ollama_config']['base_url'] = ollama_url
        
    ollama_model = os.getenv('OLLAMA_MODEL')
    if ollama_model:
        validated_config['ollama_config']['model'] = ollama_model
        
    log_path = os.getenv('LOG_PATH')
    if log_path:
        validated_config['log_config']['log_path'] = log_path
    
    # Valida la configurazione finale
    validate_config(validated_config)
    
    return validated_config

config = {
    'log_config': {
        'ts_format': '%Y-%m-%d_%H-%M-%S',
        'log_path': r'langchain\log\\',
    },
    'database_url': 'postgresql://postgres:2305@localhost:5432/postgres',
    'destination_dir': '../contratti_files',
    'ollama_config': {
        # ========== MODELLO E CONNESSIONE ==========
        'model': 'llama3.2:3b',          # Modello
        'base_url': 'http://localhost:11434',  # URL di Ollama

        # ========== PARAMETRI DI PERFORMANCE ==========
        'num_ctx': 8192,                 # Context window
        'num_predict': 1024,             # Risposte
        'num_thread': 4,                 # Thread utilizzati

        # ========== PARAMETRI DI GENERAZIONE ==========
        'temperature': 0.1,              # creatività
        'top_k': 10,                     # campionamento top-k
        'top_p': 0.9,                    # probabilità cumulativa
        'repeat_penalty': 1.1,           # Evita ripetizioni
    },
    'agent_config': {
        'max_iterations': 10,              # Iterazioni massime dell'agente
        'verbose': True,                  # Verbosità dell'agente    
        'early_stopping_method': 'generate', # Metodo di early stopping
        'max_execution_time': 180,        # Tempo massimo di esecuzione in secondi
    },
    'retriever_config': {
        'search_limit': 5,               # Limite massimo risultati ricerca
        'similarity_threshold': 0.5,     # Soglia di similarità minima
    }
}