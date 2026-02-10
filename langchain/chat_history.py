import json
from datetime import datetime
from typing import List, Dict
from dataclasses import dataclass

@dataclass
class ChatMessage:
    """Rappresenta un singolo messaggio nella cronologia della chat"""
    timestamp: datetime
    role: str
    content: str
    message_id: str = None

    def to_dict(self) -> Dict:
        """Converte il messaggio in dizionario per serializzazione"""
        return {
            'timestamp': self.timestamp.isoformat(),
            'role': self.role,
            'content': self.content,
            'message_id': self.message_id
        }

class ChatHistory:
    """Gestisce la cronologia della conversazione"""

    def __init__(self, max_messages: int = 3):
        self.messages: List[ChatMessage] = []
        self.max_messages = max_messages
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    def add_message(self, role: str, content: str) -> None:
        """Aggiunge un nuovo messaggio alla cronologia"""
        message = ChatMessage(
            timestamp=datetime.now(),
            role=role,
            content=content,
            message_id=f"{self.session_id}_{len(self.messages)}"
        )
        self.messages.append(message)

        # Mantieni solo gli ultimi 3 messaggi
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]

    def get_context_for_llm(self, max_context_messages: int = 10) -> str:
        """Restituisce il contesto della conversazione formattato per l'LLM"""
        if not self.messages:
            return ""

        recent_messages = self.messages[-max_context_messages:]
        context = "CRONOLOGIA CONVERSAZIONE:\n"
        for msg in recent_messages:
            context += f"[{msg.role.upper()}]: {msg.content}\n"

        return context + "\n"

    def get_recent_messages(self, count: int = 3) -> List[ChatMessage]:
        """Restituisce gli ultimi 3 messaggi"""
        return self.messages[-count:] if self.messages else []

    def get_message_count(self) -> int:
        """Restituisce il numero totale di messaggi nella cronologia"""
        return len(self.messages)

    def clear_history(self) -> int:
        """Cancella tutta la cronologia e restituisce il numero di messaggi rimossi"""
        message_count = len(self.messages)
        self.messages.clear()
        return message_count

    def export_to_json(self) -> str:
        """Esporta la cronologia in formato JSON"""
        return json.dumps([msg.to_dict() for msg in self.messages], indent=2)

    def import_from_json(self, json_str: str) -> bool:
        """Importa la cronologia da JSON"""
        try:
            data = json.loads(json_str)
            self.messages = []

            for msg_data in data:
                message = ChatMessage(
                    timestamp=datetime.fromisoformat(msg_data['timestamp']),
                    role=msg_data['role'],
                    content=msg_data['content'],
                    message_id=msg_data.get('message_id')
                )
                self.messages.append(message)

            return True
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"❌ Errore nell'importazione JSON: {e}")
            return False

    def save_to_file(self, filepath: str) -> bool:
        """Salva la cronologia in un file JSON"""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(self.export_to_json())
            return True
        except (OSError, IOError) as e:
            print(f"❌ Errore nel salvataggio file: {e}")
            return False

    def load_from_file(self, filepath: str) -> bool:
        """Carica la cronologia da un file JSON"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                json_str = f.read()
            return self.import_from_json(json_str)
        except FileNotFoundError:
            print(f"❌ File non trovato: {filepath}")
            return False
        except (OSError, IOError) as e:
            print(f"❌ Errore nel caricamento file: {e}")
            return False

    def get_summary_stats(self) -> Dict:
        """Restituisce statistiche sulla cronologia"""
        if not self.messages:
            return {"total_messages": 0, "user_messages": 0, "assistant_messages": 0}

        user_count = sum(1 for msg in self.messages if msg.role == "user")
        assistant_count = sum(1 for msg in self.messages if msg.role == "assistant")

        return {
            "total_messages": len(self.messages),
            "user_messages": user_count,
            "assistant_messages": assistant_count,
            "session_id": self.session_id,
            "first_message_time": self.messages[0].timestamp.isoformat() if self.messages else None,
            "last_message_time": self.messages[-1].timestamp.isoformat() if self.messages else None
        }

# Istanza per l'uso globale tramite attributo di funzione
def get_chat_history(max_messages: int = 50) -> ChatHistory:
    """Restituisce l'istanza globale della cronologia chat"""
    if not hasattr(get_chat_history, "instance") or get_chat_history.instance is None:
        get_chat_history.instance = ChatHistory(max_messages=max_messages)
    return get_chat_history.instance

def reset_chat_history(max_messages: int = 50) -> ChatHistory:
    """Resetta e restituisce una nuova istanza della cronologia"""
    get_chat_history.instance = ChatHistory(max_messages=max_messages)
    return get_chat_history.instance