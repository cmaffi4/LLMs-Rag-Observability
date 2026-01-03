from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager
from typing import Optional

from app.rag.query import rag_query
from app.observability.db import init_db, insert_feedback

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Codice da eseguire all'avvio dell'applicazione
    init_db()
    yield
    # Codice da eseguire allo spegnimento (non necessario in questo caso)

class QueryRequest(BaseModel):
    question: str

class RatingRequest(BaseModel):
    request_id: str
    rating: int = Field(..., ge=1, le=5) # Assicura che il rating sia tra 1 e 5
    comment: Optional[str] = None


app = FastAPI(title="RAG Observability - v1 demo", lifespan=lifespan)


@app.get("/")
def root():
    return {"status": "ok", "message": "RAG FED reports API v1"}


@app.post("/query")
async def query_endpoint(payload: QueryRequest):
    result = await rag_query(payload.question)
    return result

@app.post("/rate")
async def rate_endpoint(payload: RatingRequest):
    try:
        insert_feedback(
            request_id=payload.request_id,
            rating=payload.rating,
            comment=payload.comment
        )
        return {"status": "ok", "message": "Feedback registrato con successo."}
    except Exception as e:
        # In un'app reale, qui loggheremmo l'errore
        raise HTTPException(status_code=500, detail=f"Errore interno: {e}")
