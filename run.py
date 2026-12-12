# from app.core.config import get_settings
# settings= get_settings()

# print(settings.app_name)
from app.rag.vectorstore import add_documents

from app.services.ingestion import load_file ,chunk_document
from pathlib import Path
docs = load_file(Path("data/sample_kb/it_handbook.md"))

chunks = chunk_document(docs)
# print(docs)
print(len(chunks))

add_documents(chunks)
