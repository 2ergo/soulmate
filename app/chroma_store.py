from functools import lru_cache

import chromadb
from chromadb.api import ClientAPI

from app.config import settings


@lru_cache
def get_chroma_client() -> ClientAPI:
    return chromadb.PersistentClient(path=str(settings.chroma_dir))


def get_or_create_collection(name: str = "default"):
    client = get_chroma_client()
    return client.get_or_create_collection(name=name)
