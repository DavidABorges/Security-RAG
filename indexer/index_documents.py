import hashlib
import json
from pathlib import Path
from datetime import datetime

import requests

from pypdf import PdfReader
from docx import Document

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from langchain_text_splitters import RecursiveCharacterTextSplitter


# =====================================================
# CONFIGURATION
# =====================================================

DOCS_FOLDER = r"C:\Security-RAG\docs"

MANIFEST_FILE = "index_manifest.json"

OLLAMA_URL = "http://localhost:11434"

QDRANT_URL = "http://localhost:6333"

COLLECTION_NAME = "security_docs"

EMBEDDING_MODEL = "nomic-embed-text"

CHUNK_SIZE = 1500

CHUNK_OVERLAP = 100

BATCH_SIZE = 50


# =====================================================
# HASHING
# =====================================================

def sha256_file(path):

    h = hashlib.sha256()

    with open(path, "rb") as f:

        while True:

            chunk = f.read(8192)

            if not chunk:
                break

            h.update(chunk)

    return h.hexdigest()


# =====================================================
# MANIFEST
# =====================================================

def load_manifest():

    path = Path(MANIFEST_FILE)

    if not path.exists():
        return {}

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_manifest(data):

    with open(
        MANIFEST_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            data,
            f,
            indent=2
        )


# =====================================================
# DOCUMENT EXTRACTION
# =====================================================

def extract_pdf(path):

    text = []

    reader = PdfReader(path)

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text.append(page_text)

    return "\n".join(text)


def extract_docx(path):

    doc = Document(path)

    return "\n".join(
        p.text
        for p in doc.paragraphs
    )


def extract_text_file(path):

    with open(
        path,
        "r",
        encoding="utf-8",
        errors="ignore",
    ) as f:

        return f.read()


def read_document(path):

    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return extract_pdf(path)

    if suffix == ".docx":
        return extract_docx(path)

    if suffix in [".txt", ".md"]:
        return extract_text_file(path)

    return ""


# =====================================================
# EMBEDDINGS
# =====================================================

def get_embedding(text):

    response = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={
            "model": EMBEDDING_MODEL,
            "input": text,
        },
        timeout=300,
    )

    response.raise_for_status()

    return response.json()["embeddings"][0]


# =====================================================
# QDRANT
# =====================================================

client = QdrantClient(
    url=QDRANT_URL
)

print("Checking collection...")

sample_vector = get_embedding(
    "initialize collection"
)

vector_size = len(sample_vector)

collections = [
    c.name
    for c in client.get_collections().collections
]

if COLLECTION_NAME not in collections:

    print(
        f"Creating collection: "
        f"{COLLECTION_NAME}"
    )

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=vector_size,
            distance=Distance.COSINE,
        ),
    )

else:

    print(
        f"Collection exists: "
        f"{COLLECTION_NAME}"
    )


# =====================================================
# CHUNKER
# =====================================================

splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
)


# =====================================================
# LOAD MANIFEST
# =====================================================

manifest = load_manifest()

updated_manifest = manifest.copy()

docs_root = Path(DOCS_FOLDER)

supported_extensions = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
}

points_to_upload = []


# =====================================================
# PROCESS DOCUMENTS
# =====================================================

for file in docs_root.rglob("*"):

    if file.suffix.lower() not in supported_extensions:
        continue

    relative_path = str(
        file.relative_to(docs_root)
    )

    file_hash = sha256_file(file)

    category = (
        file.parent.relative_to(
            docs_root
        ).parts[0]
        if file.parent != docs_root
        else "General"
    )

    if (
        relative_path in manifest
        and manifest[relative_path]["hash"]
        == file_hash
    ):

        print(
            f"SKIP: {relative_path}"
        )

        continue

    print()
    print(
        f"INDEX: {relative_path}"
    )

    try:

        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="relative_path",
                        match=MatchValue(
                            value=relative_path
                        )
                    )
                ]
            )
        )

    except Exception:
        pass

    text = read_document(file)

    if not text.strip():

        print(
            f"Skipping empty file: "
            f"{relative_path}"
        )

        continue

    print(
        f"Characters: "
        f"{len(text):,}"
    )

    chunks = splitter.split_text(text)

    print(
        f"Chunks: "
        f"{len(chunks):,}"
    )

    for idx, chunk in enumerate(
        chunks,
        start=1
    ):

        if idx % 25 == 0:

            print(
                f"  Chunk "
                f"{idx}/{len(chunks)}"
            )

        embedding = get_embedding(chunk)

        point_id = int(
            hashlib.md5(
                f"{relative_path}{idx}".encode()
            ).hexdigest()[:15],
            16,
        )

        points_to_upload.append(

            PointStruct(
                id=point_id,
                vector=embedding,
                payload={
                    "source": file.name,
                    "relative_path": relative_path,
                    "category": category,
                    "document_type":
                        file.suffix.lower(),
                    "indexed_date":
                        str(datetime.now()),
                    "chunk_index": idx,
                    "text": chunk,
                },
            )
        )

    updated_manifest[
        relative_path
    ] = {
        "hash": file_hash,
        "last_indexed":
            str(datetime.now()),
    }


# =====================================================
# UPLOAD
# =====================================================

total = len(points_to_upload)

print()
print(
    f"Chunks Ready For Upload: "
    f"{total:,}"
)

if total:

    batch_number = 1

    for i in range(
        0,
        total,
        BATCH_SIZE
    ):

        batch = points_to_upload[
            i:i + BATCH_SIZE
        ]

        print(
            f"Uploading Batch "
            f"{batch_number} "
            f"({len(batch)} chunks)"
        )

        client.upsert(
            collection_name=COLLECTION_NAME,
            points=batch,
        )

        batch_number += 1

else:

    print(
        "No new or modified files."
    )


# =====================================================
# SAVE MANIFEST
# =====================================================

save_manifest(
    updated_manifest
)

print()
print(
    "Index Complete"
)
