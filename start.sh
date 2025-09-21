#!/bin/bash

# Exit immediately if a command exits with a non-zero status.
set -e

echo "🚀 Starting AURA Collective Services..."

# Launch the main application worker as a background process
echo "   -> Launching Main Application Worker..."
python -m src.worker &

# Launch the new ingestion worker as a background process
echo "   -> Launching Ingestion Worker..."
python -m src.ingestion_worker &

# Start the Uvicorn server in the foreground. This will be the main
# process that keeps the container running.
echo "   -> Launching FastAPI server..."
uvicorn main:app --host 0.0.0.0 --port 8008