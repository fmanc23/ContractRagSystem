import os
import json
from datetime import datetime
from PyPDF2 import PdfReader, PdfWriter
from log import Log
from config import config

class PDFPartitioner:
    """
    Classe per partizionare un file PDF in file più piccoli con tracciamento e sovrapposizione.
    Gestisce anche la verifica di file esistenti per evitare duplicazioni.
    """

    def __init__(self):
        """Inizializza il partizionatore PDF"""
        self.tracking_data = None

    def partition_pdf(self, input_path, output_directory, pages_per_file, overlap_pages=0, overwrite=False):
        """
        Partiziona un file PDF in più file più piccoli in base alle pagine con sovrapposizione opzionale.
        
        Args:
            input_path (str): Percorso del file PDF da dividere
            output_directory (str): Directory dove salvare i file PDF risultanti
            pages_per_file (int): Numero di pagine per ogni file risultante
            overlap_pages (int, optional): Numero di pagine di sovrapposizione tra file consecutivi. Default 0.
            overwrite (bool, optional): Se sovrascrivere i file esistenti. Default False.
            
        Returns:
            dict: Struttura dati con informazioni sul processo di partizionamento
            
        Raises:
            FileNotFoundError: Se il file di input non esiste
            ValueError: Se i parametri non sono validi
            IOError: Se ci sono problemi con la lettura/scrittura dei file
        """
        try:
            # Verificare che il file esista
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"Il file {input_path} non esiste.")

            # Verificare che pages_per_file sia valido
            if not isinstance(pages_per_file, int) or pages_per_file <= 0:
                raise ValueError(f"Il numero di pagine per file deve essere un intero positivo, ricevuto: {pages_per_file}")

            # Verificare che overlap_pages sia valido
            if not isinstance(overlap_pages, int) or overlap_pages < 0:
                raise ValueError(f"Il numero di pagine di sovrapposizione deve essere un intero non negativo, ricevuto: {overlap_pages}")

            # Verificare che la sovrapposizione non sia maggiore o uguale al numero di pagine per file
            if overlap_pages >= pages_per_file:
                raise ValueError(f"Le pagine di sovrapposizione ({overlap_pages}) devono essere minori del numero di pagine per file ({pages_per_file})")

            # Creare la directory di output se non esiste
            if not os.path.exists(output_directory):
                os.makedirs(output_directory)

            # Leggere il PDF di input
            try:
                pdf_reader = PdfReader(input_path)
                total_pages = len(pdf_reader.pages)
            except Exception as e:
                raise IOError(f"Errore nella lettura del file PDF: {e}")

            # Calcolare il numero di file da creare con sovrapposizione
            if overlap_pages == 0:
                # Senza sovrapposizione (comportamento originale)
                num_output_files = (total_pages + pages_per_file - 1) // pages_per_file
            else:
                # Con sovrapposizione: calcolare quanti "salti" effettivi facciamo
                effective_step = pages_per_file - overlap_pages
                num_output_files = max(1, (total_pages - overlap_pages + effective_step - 1) // effective_step)

            # Ottenere il nome del file originale senza estensione
            original_file_name = os.path.basename(input_path)
            base_name = os.path.splitext(original_file_name)[0]

            # Verificare se il file di tracciamento esiste già
            tracking_filename = f"{base_name}_tracciamento.json"
            tracking_path = os.path.join(output_directory, tracking_filename)

            # Se esiste già e non vogliamo sovrascrivere, carichiamo i dati esistenti
            existing_files = []
            if os.path.exists(tracking_path) and not overwrite:
                try:
                    with open(tracking_path, "r", encoding="utf-8") as tracking_file:
                        existing_tracking = json.load(tracking_file)
                        # Verifichiamo se la configurazione di sovrapposizione è cambiata
                        if existing_tracking.get("overlap_pages", 0) != overlap_pages:
                            Log.update_log(f"Configurazione di sovrapposizione cambiata (era {existing_tracking.get('overlap_pages', 0)}, ora {overlap_pages}). I file esistenti potrebbero non essere compatibili.")
                        # Estraiamo i nomi dei file già generati
                        existing_files = [file_info["filename"] for file_info in existing_tracking.get("split_files", [])]
                        Log.update_log(f"Trovato file di tracciamento esistente con {len(existing_files)} file già generati.")
                except Exception as e:
                    Log.update_log(f"Avviso: Impossibile leggere il file di tracciamento esistente: {e}")
                    existing_files = []

            # Preparare la struttura dati per il tracciamento
            self.tracking_data = {
                "original_file": original_file_name,
                "total_pages": total_pages,
                "pages_per_file": pages_per_file,
                "overlap_pages": overlap_pages,
                "split_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "split_files": []
            }

            # Dividere il PDF
            files_created = 0
            files_skipped = 0

            Log.update_log(f"Partizionamento con sovrapposizione di {overlap_pages} pagine")
            Log.update_log(f"Numero stimato di file da creare: {num_output_files}")

            for i in range(num_output_files):
                # Calcolare le pagine per questo file con sovrapposizione
                if overlap_pages == 0:
                    # Senza sovrapposizione (comportamento originale)
                    start_page = i * pages_per_file
                    end_page = min((i + 1) * pages_per_file, total_pages)
                else:
                    # Con sovrapposizione
                    effective_step = pages_per_file - overlap_pages
                    start_page = i * effective_step
                    end_page = min(start_page + pages_per_file, total_pages)

                # Verificare che ci siano pagine da processare
                if start_page >= total_pages:
                    break

                # Nome del file di output
                output_filename = f"{base_name}_parte_{i+1}.pdf"
                output_path = os.path.join(output_directory, output_filename)

                # Verificare se il file esiste già
                if output_filename in existing_files and not overwrite:
                    Log.update_log(f"Saltato file {output_filename} (già esistente)")
                    files_skipped += 1

                    # Aggiungiamo comunque le informazioni al tracciamento per mantenere la coerenza
                    self.tracking_data["split_files"].append({
                        "filename": output_filename,
                        "start_page": start_page + 1,  # Numero di pagina per l'utente (inizia da 1)
                        "end_page": end_page,
                        "page_count": end_page - start_page,
                        "overlap_with_previous": overlap_pages if i > 0 else 0,
                        "overlap_with_next": overlap_pages if i < num_output_files - 1 and end_page < total_pages else 0,
                        "skipped": True
                    })
                    continue

                # Creare un nuovo scrittore PDF
                pdf_writer = PdfWriter()

                # Aggiungere le pagine al nuovo PDF
                for page_num in range(start_page, end_page):
                    pdf_writer.add_page(pdf_reader.pages[page_num])

                # Salvare il file PDF
                try:
                    with open(output_path, "wb") as output_file:
                        pdf_writer.write(output_file)
                except Exception as e:
                    raise IOError(f"Errore durante la scrittura del file {output_filename}: {e}")

                # Calcolare le informazioni di sovrapposizione per questo file
                overlap_with_previous = overlap_pages if i > 0 else 0
                overlap_with_next = overlap_pages if i < num_output_files - 1 and end_page < total_pages else 0

                # Aggiungere informazioni al tracciamento
                self.tracking_data["split_files"].append({
                    "filename": output_filename,
                    "start_page": start_page + 1,  # Numero di pagina per l'utente (inizia da 1)
                    "end_page": end_page,
                    "page_count": end_page - start_page,
                    "overlap_with_previous": overlap_with_previous,
                    "overlap_with_next": overlap_with_next,
                    "skipped": False
                })

                files_created += 1
                
                # Log dettagliato per la sovrapposizione
                overlap_info = ""
                if overlap_with_previous > 0:
                    overlap_info += f" (sovrappone {overlap_with_previous} pagine con il file precedente)"
                if overlap_with_next > 0:
                    overlap_info += f" (sovrappone {overlap_with_next} pagine con il file successivo)"
                
                Log.update_log(f"Creato file {output_filename} con pagine da {start_page + 1} a {end_page}{overlap_info}")

            # Salvare il tracciamento in un file JSON
            try:
                with open(tracking_path, "w", encoding="utf-8") as tracking_file:
                    json.dump(self.tracking_data, tracking_file, indent=4, ensure_ascii=False)
                Log.update_log(f"\nInformazioni di tracciamento salvate in {tracking_filename}")
            except Exception as e:
                Log.update_log(f"Errore durante il salvataggio del file di tracciamento: {e}")

            # Stampa un riepilogo delle operazioni
            Log.update_log(f"\nRiepilogo operazione:")
            Log.update_log(f"File creati: {files_created}")
            Log.update_log(f"File saltati (già esistenti): {files_skipped}")
            Log.update_log(f"Sovrapposizione utilizzata: {overlap_pages} pagine")

            return self.tracking_data

        except Exception as e:
            Log.update_log(f"Errore durante il partizionamento del PDF: {e}")
            raise

    def get_tracking_data(self):
        """
        Restituisce la struttura dati di tracciamento dell'ultima operazione
        
        Returns:
            dict: Struttura dati di tracciamento
        """
        return self.tracking_data