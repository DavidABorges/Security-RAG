# Security-RAG Architecture

## Overview

Security-RAG is a fully local Retrieval-Augmented Generation (RAG) platform designed for cybersecurity documentation.

NOTE: Although the RAG portion of this project is "complete", there will be continuation of Zero Trust implementation according to the Agentic Trust Framework (ATF) by the Cloud Security Alliance (CSA). The desired end result will include identity, observability, validation, and alerting. This implementation only includes segmentation, as the RAG is being blocked from reaching the internet via local host firewall policies.

Features:

- Local LLM inference using Ollama
- Local embeddings using nomic-embed-text
- Qdrant vector database
- Incremental document indexing
- Open WebUI frontend
- Source citation support
- External knowledge connection
- Docker internet access blocked
- GPU accelerated inference

---

## High-Level Architecture

```mermaid
flowchart TD

    User[User]

    OWUI[Open WebUI<br/>Docker]

    QDRANT[Qdrant<br/>Docker]

    OLLAMA[Ollama<br/>Native Windows]

    QWEN[qwen3:8b]

    EMBED[nomic-embed-text]

    DOCS["C:\\Security-RAG\\docs"]

    INDEXER[index_documents.py]

    User --> OWUI

    DOCS --> INDEXER

    INDEXER --> EMBED

    EMBED --> QDRANT

    OWUI --> QDRANT

    OWUI --> OLLAMA

    OLLAMA --> QWEN
```

---

## Document Ingestion Workflow

```mermaid
flowchart LR

    DOCS["Document Repository"]

    PDF[PDF]
    DOCX[DOCX]
    TXT[TXT]
    MD[Markdown]

    INDEXER[index_documents.py]

    HASH[SHA256 Hash Check]

    CHUNKER[Chunking]

    EMBED[nomic-embed-text]

    QDRANT[security_docs Collection]

    DOCS --> PDF
    DOCS --> DOCX
    DOCS --> TXT
    DOCS --> MD

    PDF --> INDEXER
    DOCX --> INDEXER
    TXT --> INDEXER
    MD --> INDEXER

    INDEXER --> HASH
    HASH --> CHUNKER
    CHUNKER --> EMBED
    EMBED --> QDRANT
```

---

## Query Workflow

```mermaid
sequenceDiagram

    participant User

    participant OpenWebUI

    participant Qdrant

    participant Ollama

    participant Qwen3

    User->>OpenWebUI: Question

    OpenWebUI->>Ollama: Create Query Embedding

    OpenWebUI->>Qdrant: Vector Search

    Qdrant-->>OpenWebUI: Relevant Chunks

    OpenWebUI->>Qwen3: Question + Context

    Qwen3-->>OpenWebUI: Answer + Citations

    OpenWebUI-->>User: Response
```

---

## Directory Structure

```text
C:\Security-RAG
│
├── docs
│   ├── AWS
│   ├── Firewalls
│   ├── Runbooks
│   ├── Standards
│   ├── Training
│   └── VPN
│
├── indexer
│   ├── index_documents.py
│   └── index_manifest.json
│
├── qdrant-data
│
├── openwebui-data
│
└── docker-compose.yml
```

---

## Docker Components

### Open WebUI

Purpose:

- User interface
- Knowledge retrieval
- Source attribution
- Security Documentation Analyst workspace model

### Qdrant

Collection:

```text
security_docs
```

Stores:

```text
Document Chunks
Embeddings
Metadata
```

Metadata:

```json
{
  "source": "...",
  "relative_path": "...",
  "category": "...",
  "document_type": "...",
  "indexed_date": "...",
  "chunk_index": 1,
  "text": "..."
}
```

---

## Ollama Components

### Inference Model

```text
qwen3:8b
```

### Embedding Model

```text
nomic-embed-text
```

### Hardware

```text
NVIDIA RTX 4070 Ti
```

---

## Security Controls

### Restricted Internet Access

Docker outbound internet access is blocked using Windows Firewall.

Allowed:

```text
Open WebUI → Ollama
Open WebUI → Qdrant
```

Blocked:

```text
Open WebUI → Internet
Qdrant → Internet
```

### Data Residency

All documents remain local:

```text
C:\Security-RAG\docs
```

No cloud-based vectorization or inference services are used.

---

## Indexing Features

Implemented:

- Incremental indexing
- SHA256 file tracking
- File modification detection
- Category metadata
- Relative paths
- Batch uploads
- Source attribution

Future Enhancements:

- Deleted-file synchronization
- Collection-specific retrieval
- Backup automation
- Document lifecycle management
