# Project AURA - Environment Setup

This document provides instructions to launch the complete local development environment for Project AURA using Docker Compose.

## Prerequisites

-   Docker
-   Docker Compose

## 🚀 Launching the Environment

1.  **Navigate to the Root Directory**: Open a terminal and navigate to the `aura-project` directory.

2.  **Start the Services**: Run the following command to build and start all services in detached mode:
    \`\`\`bash
    docker-compose up -d
    \`\`\`

## ✅ Verifying the Services

After a minute or two for initialization, you can verify that each service's UI is running by navigating to the following URLs in your web browser:

-   **Temporal UI**: [http://localhost:8080](http://localhost:8080)
-   **Neo4j Browser**: [http://localhost:7474](http://localhost:7474)
    -   *Credentials*: \`neo4j\` / \`password\`
-   **Grafana UI**: [http://localhost:3000](http://localhost:3000)
    -   *Default Credentials*: \`admin\` / \`admin\`
-   **Prometheus UI**: [http://localhost:9090](http://localhost:9090)
-   **ChromaDB API**: [http://localhost:8000/api/v1/heartbeat](http://localhost:8000/api/v1/heartbeat)
    -   *You should see a response like \`{"nanosecond heartbeat": ...}\`*

## 🛑 Stopping the Environment

To stop all running services, execute the following command from the root directory:

\`\`\`bash
docker-compose down
\`\`\`
