from qdrant_client import QdrantClient

# 初始化 Qdrant 客户端
qdrant = QdrantClient(host="localhost", port=6334)
# 获取所有集合（collection）信息
collections = qdrant.get_collections().collections
collection_names=[col.name for col in collections]
for name in collection_names:
    print(f"删除collection: {name}")
    qdrant.delete_collection(collection_name=name)
print("完成！")

