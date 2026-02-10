import os
import json
from datetime import datetime
import PyPDF2
import ollama
from log import Log

class PDFEmbeddingGenerator:
    """
    Classe per generare embedding da un file PDF utilizzando il modello nomic-embed-text tramite Ollama.
    Genera un singolo embedding per l'intero contenuto del file PDF.
    Gestisce anche la verifica di file esistenti per evitare duplicazioni.
    """

    def __init__(self):
        """Inizializza il generatore di embedding"""
        self.embedding_data = None

    def extract_text_from_pdf(self, pdf_path):
        """
        Estrae il testo completo da un file PDF.
        
        Args:
            pdf_path (str): Percorso del file PDF
        
        Returns:
            str: Testo completo estratto dal PDF
            
        Raises:
            FileNotFoundError: Se il file PDF non esiste
            Exception: Se ci sono errori durante l'estrazione del testo
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"Il file {pdf_path} non esiste.")

        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)

                # Controlla se il PDF è protetto
                if pdf_reader.is_encrypted:
                    raise Exception("Il PDF è protetto da password")

                # Controlla se il PDF è valido
                if len(pdf_reader.pages) == 0:
                    raise Exception("Il PDF non contiene pagine")

                full_text = ""
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        text = page.extract_text() or ""
                        full_text += text + " "
                    except Exception as e:
                        Log.update_log(f"Errore nell'estrazione della pagina {page_num + 1}: {e}")
                        continue

            return full_text.strip()

        except Exception as e:
            raise Exception(f"Errore nell'estrazione del testo dal PDF: {e}")

    def generate_embedding(self, input_path, output_directory=None, overwrite=False):
        """
        Genera un singolo embedding per l'intero testo di un file PDF.
        Controlla se l'embedding esiste già e lo salta se necessario.
        
        Args:
            input_path (str): Percorso del file PDF
            output_directory (str, optional): Directory dove salvare i risultati
            overwrite (bool, optional): Se sovrascrivere i file esistenti. Default False.
            
        Returns:
            dict: Struttura dati con testo ed embedding
            
        Raises:
            FileNotFoundError: Se il file di input non esiste
            Exception: Per vari errori durante l'elaborazione
        """
        try:
            # Verificare che il file esista
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"Il file {input_path} non esiste.")

            # Creare la directory di output se specificata e non esiste
            if output_directory and not os.path.exists(output_directory):
                os.makedirs(output_directory)

            # Ottenere il nome del file originale senza estensione
            original_file_name = os.path.basename(input_path)
            base_name = os.path.splitext(original_file_name)[0]

            # Controllare se l'embedding esiste già
            if output_directory:
                embedding_filename = f"{base_name}_embedding.json"
                embedding_path = os.path.join(output_directory, embedding_filename)

                if os.path.exists(embedding_path) and not overwrite:
                    Log.update_log(f"L'embedding per {original_file_name} esiste già in {embedding_filename}, viene saltato.")

                    # Caricare i dati dell'embedding esistente
                    try:
                        with open(embedding_path, "r", encoding="utf-8") as embedding_file:
                            self.embedding_data = json.load(embedding_file)
                        Log.update_log(f"Caricato embedding esistente con dimensione: {self.embedding_data.get('embedding_dimension')}")
                        return self.embedding_data
                    except Exception as e:
                        Log.update_log(f"Avviso: Impossibile leggere il file di embedding esistente: {e}")
                        Log.update_log(f"Verrà generato un nuovo embedding.")

            # Estrarre il testo dal PDF
            Log.update_log(f"Estrazione del testo da {original_file_name}...")
            try:
                pdf_text = self.extract_text_from_pdf(input_path)
                if not pdf_text:
                    raise Exception("Nessun testo estratto dal PDF. Il file potrebbe essere vuoto o protetto.")
            except Exception as e:
                raise Exception(f"Errore nell'estrazione del testo: {e}")

            # Generare l'embedding utilizzando Ollama
            Log.update_log(f"Generazione dell'embedding con il modello nomic-embed-text tramite Ollama...")
            try:
                output = ollama.embeddings(model='nomic-embed-text', prompt=pdf_text)
                embedding = output.get('embedding')

                if not embedding:
                    raise Exception("Risposta vuota dal modello di embedding")

            except ollama.ResponseError as e:
                raise Exception(f"Errore di risposta da Ollama: {e}")
            except Exception as e:
                raise Exception(f"Errore durante la generazione dell'embedding: {e}")

            # Preparare la struttura dati
            self.embedding_data = {
                "original_file": original_file_name,
                "model": "nomic-embed-text",
                "generated_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "text_length": len(pdf_text),
                "embedding_dimension": len(embedding),
                "text": pdf_text,
                "embedding": embedding
            }

            # Salvare i risultati se è specificata una directory di output
            if output_directory:
                try:
                    with open(embedding_path, "w", encoding="utf-8") as embedding_file:
                        json.dump(self.embedding_data, embedding_file, indent=4, ensure_ascii=False)
                    Log.update_log(f"\nEmbedding salvato in {embedding_filename}")
                except Exception as e:
                    Log.update_log(f"Errore durante il salvataggio del file di embedding: {e}")

            return self.embedding_data

        except Exception as e:
            Log.update_log(f"Errore durante la generazione dell'embedding: {e}")
            raise

    def get_embedding_data(self):
        """
        Restituisce la struttura dati con l'embedding dell'ultima operazione
        
        Returns:
            dict: Struttura dati con l'embedding
        """
        return self.embedding_data