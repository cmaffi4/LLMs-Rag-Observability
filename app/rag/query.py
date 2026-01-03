import time
import uuid
from typing import List

import chromadb
import httpx
from loguru import logger

from app.observability.logger import RequestLogEntry, log_request
from app.rag.tokenizer import count_tokens

CHROMA_PATH = "chroma_db"

# Modelli Ollama che hai già
OLLAMA_EMBED_URL = "http://localhost:11434/api/embed"
EMBED_MODEL = "nomic-embed-text"

OLLAMA_GEN_URL = "http://localhost:11434/api/generate"
GEN_MODEL = "llama3.1"  # useremo questo come LLM principale


def embed_query(text: str) -> List[float]:
    """Calcola l'embedding di una singola query con Ollama."""
    with httpx.Client() as client:
        resp = client.post(
            OLLAMA_EMBED_URL,
            json={"model": EMBED_MODEL, "input": text},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        embeddings = data.get("embeddings")
        if not embeddings:
            raise RuntimeError("Nessun embedding ritornato da Ollama")
        return embeddings[0]


async def rag_query(question: str):
    """Esegue una query RAG sui report FED, misurando performance e loggando i dettagli."""
    t_start = time.perf_counter()
    log_entry = RequestLogEntry(question=question)
    
    try:
        logger.info(f"RAG query: {question!r} (request_id: {log_entry.request_id})")

        # 1) Misura la latenza di retrieval (embedding + ricerca)
        t_retrieval_start = time.perf_counter()
        q_emb = embed_query(question)
        client = chromadb.PersistentClient(path=CHROMA_PATH)
        collection = client.get_collection("fed_reports")
        results = collection.query(
            query_embeddings=[q_emb],
            n_results=4,
            include=["documents", "metadatas", "distances"],
        )
        t_retrieval_end = time.perf_counter()
        log_entry.latency_ms_retrieval = round((t_retrieval_end - t_retrieval_start) * 1000)
        
        retrieved_docs = results["documents"][0]
        log_entry.retrieved_sources = results["metadatas"][0]
        log_entry.retrieved_distances = results["distances"][0]
        
        context_chunks = []
        for doc, meta, dist in zip(retrieved_docs, log_entry.retrieved_sources, log_entry.retrieved_distances):
            context_chunks.append(
                f"From {meta.get('source_file')} (chunk {meta.get('chunk_index')}), distance={dist:.4f}:\n{doc}"
            )
        context = "\n\n---\n\n".join(context_chunks)

        prompt = f"""
Sei un assistente che risponde sulla base dei seguenti estratti di report di performance annuali della Federal Reserve (FED).

Contesto:
{context}

Domanda: {question}

Istruzioni:
- Rispondi in modo chiaro e conciso.
- Se possibile, indica a quale report/anno ti riferisci (anche solo menzionandolo nel testo).
- Se il contesto non contiene informazioni sufficienti per rispondere in modo affidabile, dillo esplicitamente.
Risposta:
"""

        # 2) Misura la latenza della chiamata LLM e stima i token
        log_entry.prompt_tokens = count_tokens(prompt)
        t_llm_start = time.perf_counter()
        async with httpx.AsyncClient() as client_http:
            resp = await client_http.post(
                OLLAMA_GEN_URL,
                json={"model": GEN_MODEL, "prompt": prompt, "stream": False},
                timeout=300,
            )
            resp.raise_for_status()
            data = resp.json()
            log_entry.answer = data.get("response", "").strip()
        t_llm_end = time.perf_counter()
        log_entry.latency_ms_llm = round((t_llm_end - t_llm_start) * 1000)
        log_entry.answer_tokens = count_tokens(log_entry.answer)

        return {
            "request_id": str(log_entry.request_id),
            "answer": log_entry.answer,
            "retrieved": log_entry.retrieved_sources,
        }

    except Exception as e:
        logger.error(f"Errore durante la RAG query {log_entry.request_id}: {e}")
        log_entry.error = str(e)
        # Rilancia l'eccezione per farla gestire a FastAPI (che la trasformerà in una 500)
        raise

    finally:
        t_end = time.perf_counter()
        log_entry.latency_ms_total = round((t_end - t_start) * 1000)
        log_request(log_entry)
        logger.info(f"Completata RAG query {log_entry.request_id} in {log_entry.latency_ms_total}ms")
