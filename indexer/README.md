# Indexer

The indexer is responsible for:

- Reading documents from the docs repository
- Extracting text
- Chunking content
- Generating embeddings using nomic-embed-text
- Uploading vectors into Qdrant
- Tracking indexed files using SHA256 hashes

## Supported Formats

- PDF
- DOCX
- TXT
- Markdown

## Run

```powershell
python index_documents.py
```

## Incremental Indexing

Unchanged files are skipped automatically.
