# RAG Observability

This project is a local-first Retrieval-Augmented Generation (RAG) application that uses Federal Reserve reports as a knowledge base. It includes a FastAPI backend for the RAG pipeline and a Streamlit dashboard for observing the performance and behavior of the RAG system.

## What is this?

Imagine you have a collection of documents (in this case, Federal Reserve reports) and you want to ask questions about them. This project provides a way to do that. It uses a technique called Retrieval-Augmented Generation (RAG) to find the most relevant information in the documents and then uses a large language model (LLM) to generate an answer.

The project also includes a dashboard that allows you to see how well the system is performing, including how long it takes to answer questions and how accurate the answers are.

## Getting Started

This guide will walk you through the entire process of setting up and running the project on your local machine.

### 1. Prerequisites

Before you begin, you will need to install a few things:

*   **Python**: This project requires Python 3.10 or higher. You can download it from the [official Python website](https://www.python.org/downloads/).
*   **uv**: This is a fast Python package manager that we use to install the project's dependencies. You can install it by opening a terminal and running the following command:

    ```bash
    pip install uv
    ```

*   **Ollama**: This is a tool that allows you to run large language models on your local machine. You can download it from the [Ollama website](https://ollama.ai/).

### 2. Installation and Setup

1.  **Clone the repository:**

    First, you need to get a copy of the project on your machine. You can do this by cloning the repository from GitHub. Open a terminal and run the following command:

    ```bash
    git clone https://github.com/your-username/rag-observability.git
    cd rag-observability
    ```

2.  **Create and activate the virtual environment:**

    It's a good practice to create a virtual environment for each Python project. This keeps the dependencies for each project separate. `uv` can create and manage this for you. Run the following command in your terminal:

    ```bash
    uv venv
    ```

    This will create a virtual environment in a `.venv` directory. To activate it, run:

    **On macOS and Linux:**
    ```bash
    source .venv/bin/activate
    ```

    **On Windows:**
    ```bash
    .venv\Scripts\activate
    ```

3.  **Install the dependencies:**

    Now that you have your virtual environment set up, you can install all of the project's dependencies with `uv`:

    ```bash
    uv sync
    ```

4.  **Set up Ollama:**

    After you have installed Ollama, you need to download the models that this project uses. Open a terminal and run the following commands:

    ```bash
    ollama pull nomic-embed-text
    ollama pull llama3.1
    ```

    This will download the `nomic-embed-text` model (used for creating embeddings) and the `llama3.1` model (used for generating answers).

5.  **Ingest the data and initialize the database:**

    The final setup step is to "ingest" the data. This process involves reading the PDF documents, splitting them into smaller chunks, creating embeddings (numerical representations) for each chunk, and storing them in a local vector database.

    This step also initializes the ChromaDB database, creating the `chroma_db` directory and the necessary files within it.

    Run the following command in your terminal:

    ```bash
    python -m app.rag.ingest
    ```

### 3. Running the Application

The project consists of two main components: a FastAPI backend and a Streamlit dashboard. You will need to run both of them in separate terminals.

1.  **Run the FastAPI Backend:**

    The FastAPI backend is the core of the application. It handles the RAG pipeline and provides an API for querying the system.

    In your first terminal, run the following command:

    ```bash
    uvicorn app.main:app --reload
    ```

    The API will be available at `http://127.0.0.1:8000`.

2.  **Run the Streamlit Dashboard:**

    The Streamlit dashboard provides a user interface for interacting with the RAG system and visualizing its performance.

    In your second terminal, run the following command:

    ```bash
    streamlit run dashboard/app.py
    ```

    The dashboard will be available at `http://localhost:8501`.

## Project Structure

Here is a brief overview of the most important files and directories in the project:

```
.
├── app/
│   ├── main.py             # The FastAPI application
│   ├── config.py           # Pydantic settings for configuration
│   ├── observability/
│   │   ├── db.py           # Logic for interacting with the database
│   │   └── logger.py       # Logic for logging requests
│   └── rag/
│       ├── ingest.py       # The script for ingesting data
│       └── query.py        # The logic for the RAG query pipeline
├── dashboard/
│   └── app.py              # The Streamlit dashboard application
├── data/
│   └── fed_reports/        # The PDF documents that are used as the knowledge base
├── pyproject.toml          # The project's metadata and dependencies
└── README.md               # This file
```
