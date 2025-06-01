# import os
# import mysql.connector
from docx import Document
# from datetime import datetime

# # 配置你的数据库连接
# db_config = {
#     'host': '127.0.0.1',
#     'user': 'root',
#     'password': '123456',
#     'database': 'doc_templates',
#     'port': 3306
# }

# 提取 Word 文本
def extract_text_from_docx(file_path):
    # print(f"Trying to open: {file_path}")
    # print("Path exists:", os.path.exists(file_path))  # True 才是有效路径
    doc = Document(file_path)
    return '\n'.join([para.text for para in doc.paragraphs])

# # 保存到数据库
# def insert_template(file_path, template_name):
#     content_text = extract_text_from_docx(file_path)

#     conn = mysql.connector.connect(**db_config)
#     cursor = conn.cursor()

#     sql = """
#         INSERT INTO document_templates (template_name, content_text)
#         VALUES (%s, %s)
#     """
#     values = (template_name, content_text)

#     cursor.execute(sql, values)
#     conn.commit()

#     print(f"插入成功，模板ID：{cursor.lastrowid}")

#     cursor.close()
#     conn.close()

# dir_path="../data/legal_document_template"
# for filename in os.listdir(dir_path):
#     if filename.endswith(".docx"):
#         file_path=os.path.join(dir_path,filename)
#     insert_template(file_path,filename)

import datetime
import re
from typing import Dict
import os
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
from sentence_transformers import SentenceTransformer
# content=extract_text_from_docx("D:/Grade3/SoftWare3/codes/iterrate3/database/data/legal_document_template/刘某交通肇事二审刑事判决书.docx")
# print(content)
qdrant = QdrantClient(host="localhost", port=6334)

collection_name = "law_templates"

qdrant.recreate_collection(
    collection_name=collection_name,
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)
# 加载中文文本向量模型
model = SentenceTransformer("shibing624/text2vec-base-chinese")

dir_path="../data/legal_document_template/"
# for filename in os.listdir(dir_path):
#     print(repr(filename))  # 输出文件名的真实字符
for filename in os.listdir(dir_path):
    points=[]
    if filename.endswith(".docx"):
        file_path=os.path.join(dir_path,filename)
        vector=model.encode(filename).tolist()
        content=extract_text_from_docx(file_path)
        print(f"Processing : {filename}")
        # print(filename)
        # print(content)
        # break
        timestamp=datetime.datetime.now().isoformat()
        points.append(PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={
                "filename":filename,
                "content":content,
                "timestamp":timestamp,
            }
        )
        )
    if points:
        qdrant.upsert(
            collection_name=collection_name,
            points=points
        )
print("完成！")