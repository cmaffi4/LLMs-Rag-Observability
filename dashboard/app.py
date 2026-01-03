import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path
import json

# Imposta il layout della pagina su 'wide' per usare più spazio
st.set_page_config(layout="wide")

from dashboard.config import settings

DB_PATH = Path(settings.db_path).resolve()

st.title("Dashboard di Osservabilità RAG")

@st.cache_data(ttl=10)
def load_data():
    """Carica i dati dal database SQLite, unendo log e feedback."""
    if not DB_PATH.exists():
        st.warning(f"File del database non trovato al percorso: {DB_PATH}")
        return pd.DataFrame()
    try:
        conn = sqlite3.connect(DB_PATH)
        # Query con LEFT JOIN per includere i feedback se esistono
        query = """
            SELECT 
                rl.*,
                rf.rating,
                rf.comment
            FROM requests_log rl
            LEFT JOIN request_feedback rf ON rl.request_id = rf.request_id
            ORDER BY rl.timestamp DESC
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        # Converte le colonne numeriche
        numeric_cols = [
            'latency_ms_total', 'latency_ms_retrieval', 'latency_ms_llm',
            'prompt_tokens', 'answer_tokens', 'rating'
        ]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        return df
    except Exception as e:
        st.error(f"Errore nel caricamento dei dati: {e}")
        return pd.DataFrame()

# Carica i dati
data = load_data()

if data.empty:
    st.warning("Nessun dato trovato nel database. Esegui qualche query sull'API.")
else:
    # Metriche principali
    st.header("Metriche Generali")
    total_requests = len(data)
    failed_requests = data['error'].notna().sum()
    success_rate = (total_requests - failed_requests) / total_requests * 100 if total_requests > 0 else 0
    avg_latency = data['latency_ms_total'].mean()
    avg_rating = data['rating'].mean()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Totale Richieste", total_requests)
    col2.metric("Richieste Fallite", failed_requests)
    col3.metric("Success Rate", f"{success_rate:.2f}%")
    col4.metric("Rating Medio", f"{avg_rating:.2f}" if not pd.isna(avg_rating) else "N/A")


    # Grafici di distribuzione
    st.header("Distribuzioni")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Latenze (ms)")
        latency_df = data[['latency_ms_retrieval', 'latency_ms_llm']].copy()
        latency_df.rename(columns={
            'latency_ms_retrieval': 'Recupero Dati',
            'latency_ms_llm': 'Generazione LLM'
        }, inplace=True)
        st.bar_chart(latency_df)

    with col2:
        st.subheader("Distribuzione dei Rating")
        if 'rating' in data and not data['rating'].dropna().empty:
            rating_counts = data['rating'].value_counts().sort_index()
            st.bar_chart(rating_counts)
        else:
            st.write("Nessun rating ancora fornito.")


    # Tabella delle ultime richieste
    st.header("Dettaglio Ultime Richieste")
    
    display_cols = [
        'timestamp', 'rating', 'question', 'answer', 'latency_ms_total', 
        'retrieved_distances', 'error', 'comment'
    ]
    display_cols = [col for col in display_cols if col in data.columns]
    
    display_df = data[display_cols].copy()
    
    # Formattazione per una migliore visualizzazione
    display_df['answer'] = display_df['answer'].str.slice(0, 150) + '...'
    if 'retrieved_distances' in display_df:
        display_df['retrieved_distances'] = display_df['retrieved_distances'].apply(
            lambda x: [round(d, 2) for d in json.loads(x)] if x and x != 'null' else []
        )

    st.dataframe(display_df, use_container_width=True)

# Aggiunge un pulsante per aggiornare i dati manualmente
if st.button('Aggiorna Dati'):
    st.cache_data.clear()
    st.rerun()
