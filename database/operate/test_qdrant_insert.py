from qdrant_client import QdrantClient

# 初始化 Qdrant 客户端
qdrant = QdrantClient(
    url="http://localhost:6334",
    prefer_grpc=False,
    check_compatibility=False
)

collection_name = "law_articles"

# 1. 检查集合是否存在
collections = qdrant.get_collections().collections
collection_names = [c.name for c in collections]

assert collection_name in collection_names, f"❌ 集合 {collection_name} 不存在！"
print(f"✅ 集合 {collection_name} 存在。")

# 2. 查询数据数量是否符合预期（这里只检查是否有数据）
count_result = qdrant.count(
    collection_name=collection_name,
    exact=True
)

assert count_result.count > 0, "❌ 集合中未检测到任何数据插入！"
print(f"✅ 集合中共检测到 {count_result.count} 条向量数据。")

# 3. 抽查一条记录是否包含 payload 和向量
records, _ = qdrant.scroll(
    collection_name=collection_name,
    with_payload=True,
    with_vectors=True,
    limit=1
)

assert records, "❌ 未能 scroll 到任何数据"
point = records[0]
assert "source_file" in point.payload, "❌ payload 中缺失 'source_file'"
assert "content" in point.payload, "❌ payload 中缺失 'content'"
assert point.vector is not None and len(point.vector) == 768, "❌ 向量为空或维度错误"

print(f"✅ 测试通过：已成功读取一条数据，文件：{point.payload['source_file']}")
