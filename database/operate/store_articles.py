import datetime
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
from sentence_transformers import SentenceTransformer
import os

# 初始化 Qdrant 客户端
# qdrant = QdrantClient(host="localhost", port=6333,check_compatibility=False)
qdrant = QdrantClient(
    url="http://localhost:6334",   # 只用 http url，不用 host/port 组合
    prefer_grpc=False,
    check_compatibility=False
)

# 集合名称
collection_name = "law_articles"

collections = qdrant.get_collections().collections
collection_names = [c.name for c in collections]

# if collection_name in collection_names:
#     print(f"Deleting existing collection: {collection_name}")
#     qdrant.delete_collection(collection_name=collection_name)

# 创建集合，向量维度为 768
qdrant.recreate_collection(
    collection_name=collection_name,
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)

# 加载文本向量模型
model = SentenceTransformer("shibing624/text2vec-base-chinese")

# 指定 Markdown 文件夹路径
directory = '../data/legal_articles'
point_id = 0

# 用空行分割文本段落
def split_by_empty_line(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()
    segments = [seg.strip() for seg in text.split("\n\n") if seg.strip()]
    return segments

# 遍历每个 Markdown 文件
for filename in os.listdir(directory):
    if filename.endswith(".md"):
        print(f"Processing file: {filename}, starting point_id={point_id}")
        file_path = os.path.join(directory, filename)
        blocks = split_by_empty_line(file_path)
        points = []
        for block in blocks:
            timestamp = datetime.datetime.now().isoformat()
            vector = model.encode(block).tolist()
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vector,
                    payload={
                        "source_file": filename,
                        "content": block,
                        "timestamp":timestamp
                    }
                )
            )
            point_id += 1

        if points:  # 如果当前文件解析出的内容不为空才执行 upsert
            qdrant.upsert(
                collection_name=collection_name,
                points=points
            )
        else:
            print(f"Skipped empty file: {filename}")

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