from zhipuai import ZhipuAI
import os
import re
from qdrant_client.models import PointStruct, VectorParams, Distance
from qdrant_client import QdrantClient
collection_name="test_articles"
qdrant = QdrantClient(
    url="http://localhost:6333",   # 只用 http url，不用 host/port 组合
    prefer_grpc=False,
    check_compatibility=False
)
qdrant.create_collection(
    collection_name=collection_name,
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)
qdrant.create_collection(
    collection_name="test_cases",
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)
qdrant.create_collection(
    collection_name="test_knowledge",
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)