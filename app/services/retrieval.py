"""
历史事件检索服务
使用 Chroma 向量数据库进行语义检索
"""
import uuid
from typing import List

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.services.embedding import embedding_service


class RetrievalService:
    """历史检索服务"""

    def __init__(self):
        chroma_path = str(settings.chroma_dir)
        self.client = chromadb.PersistentClient(
            path=chroma_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name="character_events",
            metadata={"description": "角色事件历史记录"},
        )

    def add_event(
        self,
        character_id: int,
        event_text: str,
        metadata: dict = None,
    ) -> str:
        """添加事件到向量数据库"""
        embedding_id = f"{character_id}_{uuid.uuid4().hex[:8]}"
        embedding = embedding_service.encode_single(event_text)

        self.collection.add(
            ids=[embedding_id],
            embeddings=[embedding],
            documents=[event_text],
            metadatas=[
                {
                    "character_id": character_id,
                    "event_text": event_text,
                    **(metadata or {}),
                }
            ],
        )

        return embedding_id

    def search(
        self,
        query: str,
        character_id: int = None,
        n_results: int = 3,
    ) -> List[dict]:
        """搜索相关事件"""
        query_embedding = embedding_service.encode_single(query)

        where_filter = {"character_id": character_id} if character_id else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
        )

        events = []
        if results and results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                events.append(
                    {
                        "embedding_id": results["ids"][0][i],
                        "event_text": doc,
                        "distance": results["distances"][0][i] if "distances" in results else None,
                        "metadata": results["metadatas"][0][i] if results.get("metadatas") else None,
                    }
                )

        return events

    def delete_by_character(self, character_id: int) -> None:
        """删除某个角色的所有事件"""
        results = self.collection.get(where={"character_id": character_id})
        if results and results["ids"]:
            self.collection.delete(ids=results["ids"])


retrieval_service = RetrievalService()