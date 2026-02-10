"""
Modulo per la configurazione e setup dell'agente LangChain
"""
from langchain_ollama import ChatOllama
from config import config
from retriever import Retriever
from contract_tools import ContractTools, ChatHistoryTools
from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain.tools import Tool
from log import Log

class AgentSetup:
    """Classe per configurare e inizializzare l'agente"""

    def __init__(self, validated_config=None):
        """
        Inizializza AgentSetup con configurazione validata
        
        Args:
            validated_config: Configurazione validata (opzionale, usa config default se None)
        """
        self.config = validated_config if validated_config is not None else config
        self.llm = None
        self.retriever = None
        self.agent = None
        self.contract_tools = None
        self.chat_tools = None

    def setup_complete_agent(self) -> bool:
        """Esegue il setup completo dell'agente"""
        Log.update_log("Inizializzando sistema agente...")
        print("🔄 Inizializzando sistema...")

        steps = [
            ("LLM", self.initialize_llm),
            ("Retriever", self.initialize_retriever),
            ("Tools", self.initialize_tools),
            ("Agent", self.create_agent)
        ]

        for step_name, step_func in steps:
            Log.update_log(f"Inizializzando {step_name}...")
            print(f"🔄 Inizializzando {step_name}...")
            if not step_func():
                Log.update_log(f"Errore nell'inizializzazione di {step_name}", "ERROR")
                print(f"❌ Errore nell'inizializzazione di {step_name}")
                return False

        Log.update_log("Sistema agente inizializzato completamente!")
        print("✅ Sistema inizializzato completamente!")
        return True

    def initialize_llm(self) -> bool:
        """Inizializza il modello Ollama"""
        try:
            ollama_config = self.config.get('ollama_config')
            
            if not ollama_config:
                raise ValueError("Configurazione Ollama non trovata")

            Log.update_log(f"Inizializzando LLM con modello: {ollama_config.get('model')}")
            Log.update_log(f"URL Ollama: {ollama_config.get('base_url')}")

            self.llm = ChatOllama(
                model=ollama_config.get('model'),
                base_url=ollama_config.get('base_url'),
                temperature=ollama_config.get('temperature'),
                num_ctx=ollama_config.get('num_ctx'),
                num_predict=ollama_config.get('num_predict'),
                num_thread=ollama_config.get('num_thread'),
                repeat_penalty=ollama_config.get('repeat_penalty'),
                top_k=ollama_config.get('top_k'),
                top_p=ollama_config.get('top_p')
            )

            # Test di connessione base
            Log.update_log("Testando connessione LLM...")
            test_response = self.llm.invoke("Test")
            if test_response:
                Log.update_log("LLM (Ollama) inizializzato e testato correttamente!")
                print("✅ LLM (Ollama) inizializzato e testato correttamente!")
                return True
            else:
                raise Exception("Test di connessione LLM fallito")

        except Exception as e:
            Log.update_log(f"Errore nell'inizializzazione LLM: {e}", "ERROR")
            print(f"❌ Errore nell'inizializzazione LLM: {e}")
            return False

    def initialize_retriever(self) -> bool:
        """Inizializza il retriever"""
        try:
            Log.update_log("Inizializzando retriever...")
            self.retriever = Retriever()
            
            # Test di base del retriever
            if hasattr(self.retriever, 'test_connection'):
                if not self.retriever.test_connection():
                    Log.update_log("Test connessione retriever fallito", "WARNING")
            
            Log.update_log("Retriever inizializzato con successo!")
            print("✅ Retriever inizializzato con successo!")
            return True

        except (ImportError, AttributeError) as e:
            Log.update_log(f"Errore nell'inizializzazione del retriever: {e}", "ERROR")
            print(f"❌ Errore nell'inizializzazione del retriever: {e}")
            self.retriever = None
            return False

    def initialize_tools(self) -> bool:
        """Inizializza i tools"""
        try:
            Log.update_log("Inizializzando tools...")
            
            # Verifica prerequisiti
            if not self.llm:
                raise ValueError("LLM non inizializzato")
            
            # Inizializza le classi dei tools
            self.contract_tools = ContractTools(self.retriever, self.llm)
            self.chat_tools = ChatHistoryTools()
            Log.update_log("Tools inizializzati con successo!")
            return True

        except (TypeError, AttributeError, ValueError) as e:
            Log.update_log(f"Errore nell'inizializzazione dei tools: {e}", "ERROR")
            print(f"❌ Errore nell'inizializzazione dei tools: {e}")
            return False

    def create_tools_list(self) -> list:
        """Crea la lista dei tools per l'agente"""
        return [
            Tool(
                name="search_contracts",
                func=self.contract_tools.search_contracts_by_text,
                description="""Cerca contratti nel database usando ricerca semantica avanzata. 
                Input: testo di ricerca o descrizione dell'argomento. 
                Uso: per trovare contratti simili a un tema specifico o contenenti determinate clausole."""
            ),
            Tool(
                name="database_status",
                func=self.contract_tools.check_database_status,
                description="""Controlla stato database e statistiche sui contratti. 
                Input: nessuno richiesto. 
                Uso: per verificare connessione database e ottenere statistiche generali."""
            ),
            Tool(
                name="update_embeddings",
                func=self.contract_tools.update_embeddings,
                description="""Aggiorna embeddings dei contratti per migliorare la ricerca semantica. 
                Input: opzionale, ID specifico o 'all' per tutti. 
                Uso: per processare nuovi contratti o riprocessare esistenti."""
            ),
            Tool(
                name="summarize_contract",
                func=self.contract_tools.summarize_contract,
                description="""Genera riassunto dettagliato di un contratto specifico. 
                Input: ID numerico del contratto. 
                Uso: per analisi approfondita di un contratto identificato."""
            ),
            Tool(
                name="sql_query",
                func=self.contract_tools.execute_safe_sql_query,
                description="""Esegue query SQL SELECT sicure sul database contratti. 
                Input: query SQL SELECT valida. 
                Uso: per interrogazioni specifiche sui dati, filtri avanzati, aggregazioni."""
            ),
            Tool(
                name="show_history",
                func=self.chat_tools.show_chat_history,
                description="""Mostra cronologia conversazioni precedenti. 
                Input: opzionale, numero di messaggi da mostrare. 
                Uso: per rivedere conversazioni passate."""
            ),
            Tool(
                name="clear_history", 
                func=self.chat_tools.clear_chat_history,
                description="""Cancella tutta la cronologia della conversazione. 
                Input: conferma 'yes' per procedere. 
                Uso: per reset completo della cronologia."""
            ),
            Tool(
                name="export_history",
                func=self.chat_tools.export_chat_history,
                description="""Esporta cronologia in formato JSON. 
                Input: opzionale, path file destinazione. 
                Uso: per salvare backup della conversazione."""
            ),
            Tool(
                name="history_stats",
                func=self.chat_tools.chat_history_stats,
                description="""Fornisce statistiche dettagliate sulla cronologia chat. 
                Input: nessuno richiesto. 
                Uso: per analizzare utilizzo e pattern conversazionali."""
            )
        ]

    def create_enhanced_prompt_template(self) -> PromptTemplate:
        """Crea template prompt"""
        return PromptTemplate.from_template(
            """Sei un assistente AI specializzato nell'analisi di contratti legali con accesso a un database completo.

DATABASE SCHEMA:
- Tabella 'contracts': id (INTEGER), title (TEXT), creation_date (DATE), expiration_date (DATE), 
  text_content (TEXT), text_length (INTEGER), embedding_vector (BLOB)

TOOLS DISPONIBILI:
{tools}

ISTRUZIONI OPERATIVE:
1. 🎯 USA UN SOLO TOOL per risposta quando possibile per efficienza
2. 🔄 Se un tool fallisce, prova un approccio alternativo o tool diverso
3. 📊 Fornisci sempre una risposta utile anche con dati limitati
4. 🔗 Cita sempre le fonti (ID contratti, date) nelle tue risposte
5. 📋 Per query complesse, scomponi in passi logici
6. ⚠️ Segnala sempre limitazioni o incertezze nei risultati

FORMATO RISPOSTA RICHIESTO:
Thought: [Analisi della richiesta e strategia di approccio]
Action: [nome_esatto_del_tool]
Action Input: [input_preciso_per_il_tool]
Observation: [risultato_ottenuto_dal_tool]
... (ripeti se necessario) ...
Final Answer: [Risposta completa con analisi dettagliata, fonti e raccomandazioni]

ESEMPI DI ANALISI:
- Per ricerche tematiche: usa 'search_contracts'
- Per statistiche generali: usa 'database_status'  
- Per query specifiche su date/campi: usa 'sql_query'
- Per analisi approfondite: combina ricerca + riassunto

TOOL NAMES: {tool_names}

DOMANDA UTENTE: {input}

INIZIA LA TUA ANALISI:
{agent_scratchpad}""")

    def create_agent(self) -> bool:
        """Crea agente"""
        try:
            # Verifica prerequisiti
            if not all([self.llm, self.contract_tools, self.chat_tools]):
                missing = []
                if not self.llm: missing.append("LLM")
                if not self.contract_tools: missing.append("ContractTools")
                if not self.chat_tools: missing.append("ChatHistoryTools")
                raise ValueError(f"Componenti non inizializzati: {', '.join(missing)}")

            Log.update_log("Creando lista tools migliorata...")
            tools = self.create_tools_list()
            Log.update_log(f"Creati {len(tools)} tools con descrizioni dettagliate")

            Log.update_log("Creando prompt template migliorato...")
            prompt = self.create_enhanced_prompt_template()

            # Configurazione avanzata dell'agente
            agent_config = self.config.get('agent_config', {})
            
            # Valori predefiniti migliorati
            max_iterations = agent_config.get('max_iterations', 15)
            max_execution_time = agent_config.get('max_execution_time', 300)
            verbose = agent_config.get('verbose', True)
            
            Log.update_log(f"Configurazione agente avanzata: max_iterations={max_iterations}, "
                          f"max_execution_time={max_execution_time}s, verbose={verbose}")

            # Creazione agente
            self.agent = AgentExecutor(
                agent=create_react_agent(self.llm, tools, prompt),
                tools=tools,
                verbose=verbose,
                max_iterations=max_iterations,
                max_execution_time=max_execution_time,
                handle_parsing_errors=True,
                return_intermediate_steps=True,  # Per debugging
                early_stopping_method="generate"
            )

            # Test di base dell'agente
            Log.update_log("Testando funzionalità base dell'agente...")
            try:
                test_result = self.agent.invoke({"input": "Controlla lo stato del database"})
                if test_result:
                    Log.update_log("Test agente completato con successo!")
                else:
                    Log.update_log("Test agente completato con risultati limitati", "WARNING")
            except Exception as test_error:
                Log.update_log(f"Test agente fallito: {test_error}", "WARNING")
                # Non bloccare la creazione per fallimenti di test non critici

            Log.update_log("Agente robusto creato con successo!")
            print("✅ Agente robusto creato con successo!")
            return True

        except (ValueError, TypeError, AttributeError) as e:
            Log.update_log(f"Errore nella creazione dell'agente robusto: {e}", "ERROR")
            print(f"❌ Errore nella creazione dell'agente robusto: {e}")
            return False

    def get_agent(self) -> AgentExecutor:
        """Restituisce l'agente inizializzato"""
        if not self.agent:
            raise RuntimeError("Agente non inizializzato. Eseguire setup_complete_agent() prima.")
        return self.agent

    def is_ready(self) -> bool:
        """Controlla se l'agente è pronto per l'uso con validazione completa"""
        if not self.agent:
            return False
        
        # Validazione componenti critici
        try:
            return all([
                self.llm is not None,
                self.contract_tools is not None,
                self.chat_tools is not None,
                hasattr(self.agent, 'invoke')
            ])
        except Exception:
            return False

    def get_config(self) -> dict:
        """Restituisce la configurazione utilizzata"""
        return self.config

    def get_agent_info(self) -> dict:
        """Restituisce informazioni dettagliate sull'agente"""
        if not self.is_ready():
            return {"status": "non_inizializzato", "details": "Agente non pronto"}
        
        try:
            tools_info = [{"name": tool.name, "description": tool.description} for tool in self.agent.tools]
            
            return {
                "status": "pronto",
                "tools_count": len(self.agent.tools),
                "tools": tools_info,
                "max_iterations": self.agent.max_iterations,
                "max_execution_time": self.agent.max_execution_time,
                "verbose": self.agent.verbose,
                "has_llm": self.llm is not None,
                "has_retriever": self.retriever is not None
            }
        except Exception as e:
            return {"status": "errore", "error": str(e)}

    def reset_agent(self) -> bool:
        """Reset completo dell'agente per reinizializzazione"""
        try:
            Log.update_log("Eseguendo reset dell'agente...")
            
            # Reset componenti
            self.agent = None
            self.llm = None
            self.retriever = None
            self.contract_tools = None
            self.chat_tools = None
            
            Log.update_log("Reset agente completato")
            print("🔄 Reset agente completato")
            return True
            
        except Exception as e:
            Log.update_log(f"Errore durante reset agente: {e}", "ERROR")
            return False