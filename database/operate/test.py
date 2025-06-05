from qdrant_client import QdrantClient

# 初始化 Qdrant 客户端
qdrant = QdrantClient(host="localhost", port=6334)
# 获取所有集合（collection）信息
collections = qdrant.get_collections().collections

# 打印每个集合名称
print("Collections in Qdrant:")
for col in collections:
    print(f"- {col.name}")

collection_name="law_knowledge"
collection=qdrant.get_collection("law_knowledge")
print(collection.points_count)

def get_added_files(collection_name, client):
    file_entries = {}
    offset = None
    while True:
        scroll_result, next_page = client.scroll(
            collection_name=collection_name,
            with_payload=True,
            limit=256,  # 每页不宜太大
            offset=offset
        )
        for point in scroll_result:
            payload = point.payload
            if 'source_file' in payload and 'timestamp' in payload:
                fname = payload['source_file']
                if fname not in file_entries or payload['timestamp'] < file_entries[fname]:
                    file_entries[fname] = payload['timestamp']
        if next_page is None:
            break
        offset = next_page

    sorted_files = sorted(file_entries.items(), key=lambda x: x[1])
    return [f[0] for f in sorted_files]


print("现在开始排序")
print(get_added_files(collection_name,qdrant))

print("完成！")