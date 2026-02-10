import os
from PDFPartitioner import PDFPartitioner
from PDFEmbeddingGenerator import PDFEmbeddingGenerator
from EmbeddingLoader import EmbeddingLoader
from log import Log
from config import config

def main():
    """
    Funzione principale che gestisce il partizionamento di PDF, la generazione di embedding
    e il caricamento nel database.
    """
    Log.update_log("=== PDF Partitioner & Embedding Generator con Database Loading ===")

    # Valori predefiniti
    input_path_partitions = config['input_path_partitions']
    contract_files = config['contract_files']
    embedding_files = config['embedding_files']
    pages_per_file = config['pages_per_file']
    overlap_pages = config['overlap_pages']
    overwrite = config['overwrite']

    try:
        # === FASE 1: PARTIZIONAMENTO PDF ===
        Log.update_log("\n--- Fase 1: Partizionamento del PDF ---")
        
        # Verificare che il file di input esista
        if not os.path.exists(input_path_partitions):
            raise FileNotFoundError(f"Il file di input {input_path_partitions} non esiste.")

        # Creare un'istanza della classe PDFPartitioner
        partitioner = PDFPartitioner()

        # Eseguire la divisione del PDF
        Log.update_log(f"File di input: {input_path_partitions}")
        Log.update_log(f"Directory di output: {contract_files}")
        Log.update_log(f"Pagine per file: {pages_per_file}")
        Log.update_log(f"Pagine di sovrapposizione: {overlap_pages}")
        Log.update_log(f"Modalità sovrascrittura: {'Attiva' if overwrite else 'Disattivata'}")

        tracking_data = partitioner.partition_pdf(
            input_path_partitions, 
            contract_files, 
            pages_per_file, 
            overlap_pages=overlap_pages,
            overwrite=overwrite
        )

        # Mostrare un riepilogo del partizionamento
        Log.update_log("\n--- Riepilogo Partizionamento ---")
        Log.update_log(f"File originale: {tracking_data['original_file']}")
        Log.update_log(f"Pagine totali: {tracking_data['total_pages']}")
        Log.update_log(f"Pagine per file: {tracking_data['pages_per_file']}")
        Log.update_log(f"Pagine di sovrapposizione: {tracking_data['overlap_pages']}")
        Log.update_log(f"File creati/gestiti: {len(tracking_data['split_files'])}")

        # === FASE 2: GENERAZIONE EMBEDDING ===
        Log.update_log("\n--- Fase 2: Generazione Embedding ---")
        
        # Creare un'istanza del generatore di embedding
        generator = PDFEmbeddingGenerator()

        Log.update_log(f"Directory file contratto: {contract_files}")
        Log.update_log(f"Directory file embedding: {embedding_files}")
        Log.update_log(f"Modalità sovrascrittura: {'Attiva' if overwrite else 'Disattivata'}")

        # Generare gli embedding per tutti i file nella directory
        embedding_stats = generate_embeddings_for_directory(generator, contract_files, embedding_files, overwrite)

        # === FASE 3: CARICAMENTO NEL DATABASE ===
        Log.update_log("\n--- Fase 3: Caricamento Embedding nel Database ---")
        
        # Creare un'istanza del loader di embedding
        embedding_loader = EmbeddingLoader()

        # Caricare tutti gli embedding generati nel database
        loading_stats = embedding_loader.load_embeddings_from_directory(embedding_files, overwrite)

        # === REPORT FINALE ===
        Log.update_log("\n=== REPORT FINALE ===")
        Log.update_log("--- Partizionamento PDF ---")
        Log.update_log(f"File partizionati: {len(tracking_data['split_files'])}")
        
        Log.update_log("--- Generazione Embedding ---")
        Log.update_log(f"Embedding generati: {embedding_stats['processed']}")
        Log.update_log(f"File saltati: {embedding_stats['skipped']}")
        Log.update_log(f"Errori: {embedding_stats['errors']}")
        
        Log.update_log("--- Caricamento Database ---")
        Log.update_log(f"Embedding caricati nel DB: {loading_stats['loaded']}")
        Log.update_log(f"Embedding saltati (già esistenti): {loading_stats['skipped']}")
        Log.update_log(f"Errori di caricamento: {loading_stats['errors']}")

    except Exception as e:
        Log.update_log(f"\nERRORE: {e}")
        Log.update_log("Programma terminato con errori.")
        return 1

    Log.update_log("\nOperazione completata con successo!")
    return 0


def generate_embeddings_for_directory(generator, input_directory, output_directory, overwrite=False):
    """
    Elabora tutti i file PDF in una directory generando embedding.
    Evita di rigenerare embedding già esistenti se non richiesto.
    
    Args:
        generator (PDFEmbeddingGenerator): Istanza del generatore di embedding
        input_directory (str): Directory contenente i file PDF da elaborare
        output_directory (str): Directory dove salvare i file di embedding
        overwrite (bool, optional): Se sovrascrivere file esistenti. Default False.
        
    Returns:
        dict: Statistiche dell'elaborazione (processed, skipped, errors)
        
    Raises:
        FileNotFoundError: Se la directory di input non esiste
    """
    if not os.path.exists(input_directory):
        raise FileNotFoundError(f"La directory {input_directory} non esiste.")

    # Assicurarsi che esista la directory di output
    if not os.path.exists(output_directory):
        os.makedirs(output_directory)
        Log.update_log(f"Creata directory di output {output_directory}")

    # Filtrare solo i file PDF
    pdf_files = [f for f in os.listdir(input_directory) if f.lower().endswith('.pdf')]

    if not pdf_files:
        Log.update_log(f"Nessun file PDF trovato nella directory {input_directory}")
        return {"processed": 0, "skipped": 0, "errors": 0}

    Log.update_log(f"Trovati {len(pdf_files)} file PDF da elaborare...")

    # Contatori per il report finale
    files_processed = 0
    files_skipped = 0
    files_with_errors = 0

    for pdf_file in pdf_files:
        input_path = os.path.join(input_directory, pdf_file)
        Log.update_log(f"Elaborazione di {pdf_file}...")

        try:
            # Verificare se esiste già un embedding per questo file
            base_name = os.path.splitext(pdf_file)[0]
            embedding_path = os.path.join(output_directory, f"{base_name}_embedding.json")

            if os.path.exists(embedding_path) and not overwrite:
                Log.update_log(f"Embedding per {pdf_file} già esistente, viene saltato.")
                files_skipped += 1
                continue

            # Generare l'embedding
            embedding_data = generator.generate_embedding(input_path, output_directory, overwrite)
            Log.update_log(f"Embedding generato con successo per {pdf_file}")
            Log.update_log(f"Dimensione embedding: {embedding_data['embedding_dimension']}")
            Log.update_log(f"Lunghezza testo: {embedding_data['text_length']} caratteri")
            files_processed += 1

        except Exception as e:
            Log.update_log(f"Errore nell'elaborazione di {pdf_file}: {e}")
            files_with_errors += 1

    # Report finale
    Log.update_log("\n--- Report elaborazione embedding ---")
    Log.update_log(f"File elaborati con successo: {files_processed}")
    Log.update_log(f"File saltati (già esistenti): {files_skipped}")
    Log.update_log(f"File con errori: {files_with_errors}")

    return {
        "processed": files_processed,
        "skipped": files_skipped,
        "errors": files_with_errors
    }


if __name__ == "__main__":
    # Inizializza il logger
    Log.initLogger(config['log_config']['log_path'], config['log_config']['ts_format'])
    Log.update_log("Avvio del sistema di PDF Partitioner & Embedding Generator con Database Loading")

    exit_code = main()
    exit(exit_code)