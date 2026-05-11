"""
文本向量化服务
使用阿里云 DashScope Embedding API
不需要下载模型，直接调用 API
"""
from typing import List
import httpx

from app.config import settings


class EmbeddingService:
    """文本向量化服务 - 使用阿里云 Embedding API"""

    def __init__(self):
        self.api_key = settings.dashscope_api_key
        self.api_base = "https://dashscope.aliyuncs.com/api/v1"

    def encode(self, texts: List[str]) -> List[List[float]]:
        """
        将文本列表转换为向量

        参数：
        - texts: 文本列表

        返回：
        - 向量列表，每个向量是 float 列表
        """
        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY 未设置")

        embeddings = []
        for text in texts:
            embedding = self._get_embedding(text)
            embeddings.append(embedding)
        return embeddings

    def encode_single(self, text: str) -> List[float]:
        """
        将单个文本转换为向量

        参数：
        - text: 文本

        返回：
        - 向量，float 列表
        """
        return self._get_embedding(text)

    def _get_embedding(self, text: str) -> List[float]:
        """
        调用阿里云 Embedding API 获取文本向量
        """
        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY 未设置")

        url = f"{self.api_base}/services/embeddings/text-embedding/text-embedding"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "text-embedding-v3",
            "input": {
                "texts": [text]
            }
        }

        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()

            result = response.json()

            if "error" in result:
                raise Exception(f"Embedding API 错误: {result['error']}")

            # 提取 embedding 向量
            output = result.get("output", {})
            embeddings = output.get("embeddings", [])

            if embeddings:
                return embeddings[0].get("embedding", [])

            raise Exception(f"Embedding 返回格式异常: {result}")

        except httpx.HTTPStatusError as e:
            raise Exception(f"Embedding HTTP 错误: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise Exception(f"Embedding 调用失败: {str(e)}")


# 全局实例
embedding_service = EmbeddingService()