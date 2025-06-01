import datetime
import re
from typing import Dict
import os
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
from sentence_transformers import SentenceTransformer

def split_markdown_by_title(file_path, title_pattern=r"^###\s*(.*)"):
    """
    读取 Markdown 文件，并按照指定标题分块。
    
    Args:
        file_path (str): Markdown 文件路径
        title_pattern (str): 用于匹配标题的正则表达式（默认匹配 ### 标题）

    Returns:
        List[Dict]: 每个块是一个 dict，包含 id、title、text
    """
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 使用正则查找所有标题及其位置
    matches = list(re.finditer(title_pattern, content, flags=re.MULTILINE))
    blocks = []

    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        title = match.group(1).strip()
        text = content[start:end].strip()
        block = {
            "title": title,
            "text": text
        }
        blocks.append(block)
    
    return blocks

qdrant = QdrantClient(host="localhost", port=6334)

collection_name = "law_knowledge"

qdrant.recreate_collection(
    collection_name=collection_name,
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)
# 加载中文文本向量模型
model = SentenceTransformer("shibing624/text2vec-base-chinese")
root_dir="../data/legal_knowledge"
target_dirs=[name for name in os.listdir(root_dir) if os.path.isdir(os.path.join(root_dir,name))]

for dir in target_dirs:
    dir_path=os.path.join(root_dir,dir)
    for filename in os.listdir(dir_path):
        print(f"Processing: {dir} {filename}")
        if filename.endswith(".md"):
            file_path=os.path.join(dir_path,filename)
        blocks=split_markdown_by_title(file_path)
        points=[]
        for block in blocks:
            timestamp=datetime.datetime.now().isoformat()
            vector=model.encode(block["text"]).tolist()
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vector,
                    payload={
                        "source_file":dir,
                        "timestamp":timestamp,
                        "title":block["title"],
                        "content":block["text"],
                    }
                )
            )
        if points:
            qdrant.upsert(
                collection_name=collection_name,
                points=points
            )
        else:
            print(f"Skipped empty file:{dir}{filename}")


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