# src/ingestion_worker.py
import asyncio
import os
from temporalio.client import Client
from temporalio.worker import Worker
from temporalio import activity, workflow
from datetime import timedelta
from typing import List, Dict, Any

# --- Constants ---
CHROMA_HOST = os.getenv("CHROMA_HOST", "chroma")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", 8000))

# --- Helper Functions ---

def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Splits a long text into smaller, overlapping chunks."""
    if not isinstance(text, str):
        return []
    
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - chunk_overlap
    return chunks

# --- Activities for the Ingestion Pipeline ---

@activity.defn
async def process_document(source_path: str) -> str:
    """
    Uses PyMuPDF to open a document from a local path and extract all text.
    """
    import fitz  # MOVED: Import is now local to the activity
    activity.logger.info(f"Processing document from {source_path}...")
    try:
        doc = fitz.open(source_path)
        full_text = ""
        for page in doc:
            full_text += page.get_text()
        
        activity.logger.info(f"Successfully extracted {len(full_text)} characters from {source_path}.")
        return full_text
    except Exception as e:
        activity.logger.error(f"Failed to process document {source_path}: {e}")
        raise

@activity.defn
async def chunk_and_embed_text(text: str) -> List[Dict[str, Any]]:
    """
    Takes raw text, chunks it, and generates vector embeddings for each chunk.
    """
    from sentence_transformers import SentenceTransformer # MOVED: Import is now local
    activity.logger.info(f"Starting chunking and embedding for text of length {len(text)}.")
    
    chunks = chunk_text(text, chunk_size=1000, chunk_overlap=200)
    if not chunks:
        activity.logger.warning("Text resulted in no chunks. Skipping embedding.")
        return []

    activity.logger.info(f"Text split into {len(chunks)} chunks.")
    
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    activity.logger.info("Generating embeddings for all chunks...")
    embeddings = model.encode(chunks)
    activity.logger.info("Embeddings generated successfully.")

    chunked_data = [
        {"chunk": chunk, "embedding": embedding.tolist()}
        for chunk, embedding in zip(chunks, embeddings)
    ]

    return chunked_data

@activity.defn
async def store_in_vector_db(source_path: str, chunked_data: List[Dict[str, Any]]) -> int:
    """
    Stores the processed chunks and their embeddings in the ChromaDB vector store.
    """
    import chromadb # MOVED: Import is now local
    if not chunked_data:
        activity.logger.info("No chunked data to store. Exiting.")
        return 0

    activity.logger.info(f"Connecting to ChromaDB to store {len(chunked_data)} chunks.")
    
    try:
        client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        collection = client.get_or_create_collection("aura-memory")

        documents = [item['chunk'] for item in chunked_data]
        embeddings = [item['embedding'] for item in chunked_data]
        ids = [f"{source_path}_chunk_{i}" for i in range(len(documents))]

        collection.add(
            embeddings=embeddings,
            documents=documents,
            ids=ids
        )
        
        count = len(documents)
        activity.logger.info(f"Successfully stored {count} documents in ChromaDB.")
        return count
    except Exception as e:
        activity.logger.error(f"Failed to store documents in ChromaDB: {e}")
        raise

# --- Ingestion Workflow Definition ---

@workflow.defn
class IngestionWorkflow:
    """
    Orchestrates the multi-modal ingestion of a single data source.
    """
    @workflow.run
    async def run(self, source_path: str) -> str:
        workflow.logger.info(f"IngestionWorkflow started for source: {source_path}")

        extracted_text = await workflow.execute_activity(
            process_document,
            source_path,
            start_to_close_timeout=timedelta(minutes=5),
        )

        chunked_data = await workflow.execute_activity(
            chunk_and_embed_text,
            extracted_text,
            start_to_close_timeout=timedelta(minutes=10),
        )

        num_stored = await workflow.execute_activity(
            store_in_vector_db,
            args=[source_path, chunked_data],
            start_to_close_timeout=timedelta(minutes=5),
        )

        workflow.logger.info("IngestionWorkflow completed.")
        return f"Successfully processed and stored {num_stored} chunks from {source_path} in the vector store."

# --- Worker Main Execution Block ---

async def main():
    client = await Client.connect("temporal:7233")
    worker = Worker(
        client,
        task_queue="aura-ingestion-task-queue",
        workflows=[IngestionWorkflow],
        activities=[process_document, chunk_and_embed_text, store_in_vector_db],
    )
    print("Ingestion worker started. Waiting for workflows...")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())