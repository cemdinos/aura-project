# src/worker.py
import asyncio
from temporalio.client import Client
from temporalio.worker import Worker

from src.agents.research_analyst import (
    ResearchWorkflow,
    retrieve_rag_context,
    grade_retrieved_context,
    perform_web_search,
)

async def main():
    client = await Client.connect("temporal:7233")
    worker = Worker(
        client,
        task_queue="aura-task-queue",
        workflows=[ResearchWorkflow],
        activities=[
            retrieve_rag_context,
            grade_retrieved_context,
            perform_web_search,
        ],
    )
    print("Main application worker started. Waiting for workflows...")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())