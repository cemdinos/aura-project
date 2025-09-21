# src/trigger_ingestion.py
import asyncio
import argparse
import uuid
from temporalio.client import Client

async def main(args):
    """Connects to Temporal and triggers the ingestion workflow."""
    try:
        client = await Client.connect("localhost:7233")

        workflow_id = f"ingestion-workflow-{uuid.uuid4()}"

        print(f"Triggering IngestionWorkflow (ID: {workflow_id}) for file: {args.file_path}")

        # Execute the workflow and pass the file path as an argument
        result = await client.execute_workflow(
            "IngestionWorkflow",
            args.file_path,
            id=workflow_id,
            task_queue="aura-ingestion-task-queue",
        )

        print(f"\nWorkflow completed successfully.")
        print(f"Result: {result}")

    except Exception as e:
        print(f"\nAn error occurred: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Trigger the AURA Ingestion Workflow.")
    parser.add_argument(
        "file_path",
        type=str,
        help="The local path to the document to be ingested.",
    )
    args = parser.parse_args()
    asyncio.run(main(args))