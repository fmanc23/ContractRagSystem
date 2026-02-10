import os

config = {
    'log_config': {
        'ts_format': '%Y-%m-%d_%H-%M-%S',
        'log_path': os.getenv('LOG_PATH', 'database/log/'),
    },
    'input_path_partitions': os.getenv('INPUT_PATH_PARTITIONS', ''),
    'contract_files': os.getenv('CONTRACT_FILES', 'contract_files'),
    'embedding_files': os.getenv('EMBEDDING_FILES', 'embedding_files'),
    'pages_per_file': 10,
    'overlap_pages': 1,
    'overwrite': False,
    'database_url': os.getenv('DATABASE_URL', 'postgresql://postgres:password@localhost:5432/postgres'),
    'destination_dir': '../contratti_files'
}
