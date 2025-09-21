# src/agents/research_analyst.py

import os
from datetime import timedelta
import json

# Note: 'chromadb' import is removed from here
from pydantic import BaseModel, Field
from temporalio import activity, workflow
from typing import List, Dict, Any

# --- Constants ---
CHROMA_HOST = os.getenv("CHROMA_HOST", "chroma")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", 8000))

# --- Data Models for Structured IO ---

class ContextGrade(BaseModel):
    is_sufficient: bool = Field(description="True if the context is sufficient to answer the query, otherwise False.")
    score: float = Field(description="The confidence score (0.0 to 1.0) of the context's sufficiency.")
    reason: str = Field(description="A brief justification for the sufficiency decision.")

# --- Agent Logic and Database Connections ---

class ResearchAnalyst:
    def __init__(self):
        import chromadb # MOVED: Import is now local to the class init
        try:
            self.chroma_client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
            self.chroma_client.heartbeat()
            self.collection = self.chroma_client.get_or_create_collection(name="aura_knowledge_base")
            activity.logger.info("Successfully connected to ChromaDB.")
        except Exception as e:
            activity.logger.error(f"Failed to connect to ChromaDB: {e}")
            raise
    
    def retrieve_context(self, query: str, n_results: int = 5) -> str:
        if not self.collection:
            raise ConnectionError("ChromaDB collection is not available.")
        activity.logger.info(f"Retrieving context for query: '{query}'")
        results: Dict[str, Any] = self.collection.query(query_texts=[query], n_results=n_results)
        documents: List[str] = results.get('documents', [[]])[0]
        if not documents:
            activity.logger.warning(f"No context found for query: '{query}'")
            return "No relevant context found in the knowledge base."
        return "\n---\n".join(documents)

    def grade_context_with_llm(self, query: str, context: str) -> ContextGrade:
        activity.logger.info("Grading context with LLM...")
        mock_score = 0.55 
        mock_response = ContextGrade(
            is_sufficient=mock_score > 0.5,
            score=mock_score,
            reason="The provided context is related but does not fully answer the query."
        )
        return mock_response

# --- Scout Agent for External Web Search ---

class ScoutAgent:
    def search(self, query: str) -> str:
        activity.logger.info(f"Performing simulated web search for: '{query}'")
        return f"This is new information from a simulated web search about '{query}'."

# --- Temporal Activity Definitions ---

@activity.defn
async def retrieve_rag_context(query: str) -> str:
    activity.logger.info("RAG activity started.")
    analyst = ResearchAnalyst()
    context = analyst.retrieve_context(query)
    return context

@activity.defn
async def grade_retrieved_context(query: str, context: str) -> str:
    activity.logger.info("Context grading activity started.")
    analyst = ResearchAnalyst()
    grade = analyst.grade_context_with_llm(query, context)
    return grade.model_dump_json()

@activity.defn
async def perform_web_search(query: str) -> str:
    activity.logger.info("Web search activity started.")
    scout = ScoutAgent()
    new_context = scout.search(query)
    return new_context

# --- Temporal Workflow Definition ---

@workflow.defn
class ResearchWorkflow:
    @workflow.run
    async def run(self, query: str, confidence_threshold: float = 0.7) -> str:
        workflow.logger.info(f"ResearchWorkflow started for query: '{query}'")

        initial_context = await workflow.execute_activity(
            retrieve_rag_context,
            query,
            start_to_close_timeout=timedelta(seconds=60),
        )

        grade_json = await workflow.execute_activity(
            grade_retrieved_context,
            args=[query, initial_context],
            start_to_close_timeout=timedelta(seconds=90),
        )
        
        grade = ContextGrade.model_validate_json(grade_json)

        if grade.score >= confidence_threshold:
            workflow.logger.info(f"Confidence score ({grade.score:.2f}) met threshold. Proceeding with generation.")
            final_answer = f"Final Answer (from internal context): {initial_context}"
        else:
            workflow.logger.info(f"Confidence score ({grade.score:.2f}) is below threshold. Triggering web search.")
            
            new_context = await workflow.execute_activity(
                perform_web_search,
                query,
                start_to_close_timeout=timedelta(seconds=120)
            )
            
            final_answer = f"Final Answer (from web search): {new_context}"

        workflow.logger.info("ResearchWorkflow completed.")
        return final_answer