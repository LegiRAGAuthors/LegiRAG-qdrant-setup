import datetime
import re
from typing import Dict
import os
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
from sentence_transformers import SentenceTransformer
from parse_law import find_law_article_by_arabic_id
from zhipuai import ZhipuAI
import logging

# 创建 logs 目录（如果不存在）
log_dir = os.path.join(os.path.dirname(__file__), "../logs")
os.makedirs(log_dir, exist_ok=True)

# 创建你自己的 logger
logger = logging.getLogger("case_logger")
logger.setLevel(logging.INFO)  # 只输出 info 及以上
logger.propagate = False  # 防止传播到 root logger，避免第三方日志混入

# 设置日志输出格式
formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

# 文件处理器
file_handler = logging.FileHandler(os.path.join(log_dir, "case_processing.log"), encoding="utf-8")
file_handler.setFormatter(formatter)

# 终端处理器
stream_handler = logging.StreamHandler()
stream_handler.setFormatter(formatter)

# 添加处理器
logger.addHandler(file_handler)
logger.addHandler(stream_handler)

# 禁用所有其他模块的日志
logging.getLogger().handlers.clear()  # 清除 root logger 的 handler
logging.getLogger().setLevel(logging.CRITICAL + 1)  # 设置 root logger 为不会输出任何信息


# ---------------------- Step 1: 解析单个案件 ----------------------
def parse_case(file_path: str) -> Dict:
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()

    # 提取事实描述
    fact_match = re.search(r'\*\*事实描述:\*\*\s*(.*?)\n\s*\*\*标注信息:\*\*', text, re.S)
    fact = fact_match.group(1).strip() if fact_match else ""

    # 提取标注信息
    def extract(pattern, default=""):
        match = re.search(pattern, text)
        return match.group(1).strip() if match else default

    law_id_str = extract(r'\*\*相关法条:\*\*\s*(.*)')
    law_ids = [int(i.strip()) for i in law_id_str.split(',') if i.strip().isdigit()]
    laws=''
    for id in law_ids:
        laws+=find_law_article_by_arabic_id(id)
        laws+=' '
    timestamp = datetime.datetime.now().isoformat()
    try:
        response=client.chat.completions.create(
            model="GLM-4-Flash-250414",
            messages=[{"role":"user","content":f"请阅读以下案例内容,为该案例起一个简洁、准确、有辨识度的名字（10字以内）。案例内容：{fact},返回一个名字即可"}],
        )
        case_name=response.choices[0].message.content
    except Exception as e:
        logger.info(f"⚠️ 处理文件 {file_path} 时出错，原因：{e}")
        return None  # 跳过该文件
    payload = {
        "事实描述":fact,
        "被告": extract(r'\*\*被告:\*\*\s*(.*)'),
        "罚款": extract(r'\*\*罚款:\*\*\s*(.*)'),
        "罪名": extract(r'\*\*罪名:\*\*\s*(.*)'),
        "相关法条":laws,
        "死刑": extract(r'\*\*死刑:\*\*\s*(.*)'),
        "无期徒刑": extract(r'\*\*无期徒刑:\*\*\s*(.*)'),
        "有期徒刑": extract(r'\*\*有期徒刑:\*\*\s*(.*)'),
        "案件名":case_name,
        "timestamp":timestamp
    }

    return {
        "fact": fact,
        "payload": payload
    }

# # ---------------------- Step 2: 初始化 Qdrant 和模型 ----------------------
client=ZhipuAI(api_key="26ec4b62d4344fd6b851873c73ef9a00.rw0lulAVh8koF3ji")
# print(parse_case("../data/cases_data_valid/case_17116.md"))
qdrant = QdrantClient(host="localhost", port=6334)

collection_name = "law_cases"

# 删除旧集合并重新创建
qdrant.recreate_collection(
    collection_name=collection_name,
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)

# 加载中文文本向量模型
model = SentenceTransformer("shibing624/text2vec-base-chinese")

# ---------------------- Step 3: 遍历目录上传案件 ----------------------
# dir_paths = ['../data/cases_data_test', '../data/cases_data_train', '../data/cases_data_valid']
dir_paths=["../data/cases_data_test"]
point_id = 49386
for directory in dir_paths:
    if not os.path.exists(directory):
        logger.info(f"❌ 目录不存在: {directory}")
        continue

    for filename in os.listdir(directory):
        if filename.endswith(".md"):
            file_path = os.path.join(directory, filename)
            logger.info(f"📄 正在处理: {file_path}")

            case = parse_case(file_path)
            if case is None:
                continue
            vector = model.encode(case['fact'])

            point = PointStruct(
                id=str(uuid.uuid4()),
                vector=vector.tolist(),
                payload=case['payload']
            )
            logger.info(f"当前文件的案件名为:{case['payload']['案件名']}")
            qdrant.upsert(
                collection_name=collection_name,
                points=[point]
            )
            point_id += 1

logger.info("完成了train部分的按键插入")
logger.info(f"point_id:{point_id}")
logger.info("="*100)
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
            if '案件名' in payload and 'timestamp' in payload:
                fname = payload['案件名']
                if fname not in file_entries or payload['timestamp'] < file_entries[fname]:
                    file_entries[fname] = payload['timestamp']
        if next_page is None:
            break
        offset = next_page

    sorted_files = sorted(file_entries.items(), key=lambda x: x[1], reverse=True)
    return [f[0] for f in sorted_files]


logger.info("现在开始排序")
logger.info(get_added_files(collection_name,qdrant))