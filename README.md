# 📄 Contract RAG System

A Retrieval-Augmented Generation (RAG) system for intelligent contract analysis, powered by PDF embeddings, PostgreSQL/pgvector, and a LangChain ReAct agent with a Streamlit conversational interface.

## 📊 Results

  Evaluated on 50 legal documents and 50 test scenarios:

  | Search method | Top-1 | Top-5 | Top-10 |
  |---|---|---|---|
  | Keyword search | 0.62 | 0.78 | 0.85 |
  | TF-IDF | 0.68 | 0.81 | 0.88 |
  | Vector search | 0.79 | 0.83 | 0.91 |
  | **Vector + keyword hybrid** | **0.86** | **0.94** | **0.97** |

  - GDPR gap identification across 32 contracts in 6.8 s, 94% verified accuracy
  - User evaluation (8 evaluators): overall satisfaction 4.2 / 5

## 🏗️ Architecture

The project follows a three-stage ETL pipeline:

1. **PDF Partitioning** — Splits large contract PDFs into manageable chunks with configurable page overlap
2. **Embedding Generation** — Generates vector embeddings for each partition using Ollama
3. **Database Loading** — Stores embeddings in PostgreSQL with the pgvector extension for semantic search

A **Streamlit** web interface backed by a **LangChain ReAct agent** allows users to query contracts in natural language.

## 📋 Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai/) installed and running
- PostgreSQL with [pgvector](https://github.com/pgvector/pgvector) extension
- Conda (optional, for environment management)

## 🚀 Getting Started

```bash
# Clone the repository
git clone https://github.com/fmanc23/ContractRagSystem.git
cd ContractRagSystem

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your actual values

# Initialize the pgvector database
python setup_pgvector.py

# Run the full pipeline (partitioning + embedding + loading)
python main.py

# Launch the web interface
streamlit run interface.py
```

## 📁 Project Structure

| File | Description |
|------|-------------|
| `main.py` | Entry point for the ETL pipeline |
| `interface.py` | Streamlit UI for querying contracts |
| `agent_setup.py` | LangChain ReAct agent configuration |
| `contract_tools.py` | Agent tools (contract search, chat history) |
| `retriever.py` | Semantic retriever powered by pgvector |
| `PDFPartitioner.py` | PDF partitioning with page overlap |
| `PDFEmbeddingGenerator.py` | Embedding generation via Ollama |
| `EmbeddingLoader.py` | Embedding loader for database ingestion |
| `connection.py` | Database connection manager |
| `setup_pgvector.py` | Initial pgvector database setup |
| `models.py` | SQLAlchemy models |
| `config.py` | Centralized configuration |
| `chat_history.py` | Conversation history management |
| `log.py` | Logging utility |
| `run.sh` | Bash script for automated execution |

## ⚙️ Configuration

Create a `.env` file in the project root (see `.env.example`):

```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/postgres
INPUT_PATH_PARTITIONS=/path/to/contract.pdf
CONTRACT_FILES=./contract_files
EMBEDDING_FILES=./embedding_files
```

## 🛠️ Tech Stack

- **LLM**: Ollama (local inference)
- **Framework**: LangChain (ReAct agent)
- **Vector Store**: PostgreSQL + pgvector
- **Frontend**: Streamlit
- **Embeddings**: Ollama embedding models
- **ORM**: SQLAlchemy

## 📝 License

This project was developed as part of a Master's thesis.
