"""读取已有 Chunk，用 Embedding 模型建立 HR Chroma 知识库。
负责进行模型并存储到数据库
"""

import sys
from pathlib import Path

from langchain_chroma import Chroma


PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from ai.LoadChroma import CHROMA_PATH, COLLECTION_NAME
from ai.LoadEmbeddingModel import MODEL_NAME, MODEL_PATH, load_embedding_model
from create_data.TextSplit import load_data, split_data


def build_kb(persist_directory=CHROMA_PATH):
    _, documents = load_data()
    chunks = split_data(documents)

    # 同一知识行按顺序编号；
    # 生成固定 ID 使重复建库更新原记录，不生成副本。
    chunk_numbers = {}
    chunk_ids = []
    for chunk in chunks:
        knowledge_id = chunk.metadata["id"]
        #记录每一条原始知识产生多少个chunk
        chunk_numbers[knowledge_id] = chunk_numbers.get(knowledge_id, 0) + 1
        #保存所有chunk的是最终唯一编号
        chunk_id = f"{knowledge_id}-{chunk_numbers[knowledge_id]}"
        #编号也存入chunkeMeatadata
        chunk.metadata["chunk_id"] = chunk_id
        chunk_ids.append(chunk_id)

    print("Embedding 模型：", MODEL_NAME)
    print("模型位置：", MODEL_PATH)
    print("Document：", len(documents), "Chunk：", len(chunks))

    # Chroma.from_documents 将 Chunk 向量化并持久化，保留正文与 Metadata。
    vector_db = Chroma.from_documents(
        documents=chunks,                   #把切分好的chunk交给chroma
        embedding=load_embedding_model(),   #提供Embedding 模型，用来生成向量
        ids=chunk_ids,                      #给每条Chunk指定唯一编号
        collection_name=COLLECTION_NAME,    #指定 Chroma 集合名称
        persist_directory=str(persist_directory), #指定数据库保存在磁盘的哪个目录
        collection_metadata={               #给集合设置配置及附加信息
            "hnsw:space": "cosine", "embedding_model": MODEL_NAME},
    )
    print("Chroma 已保存知识数：", len(vector_db.get(include=[])["ids"]))
    print("保存目录：", persist_directory)
    return vector_db

#最终chroma保存内容
# 一条向量知识记录
# - ID： HR001-1
# - 正文： 员工入职相关制度内容
# - Metadata： 原始知识 ID、来源、章节、类别、Chunk ID 等
# - Embedding： 一组代表这段文本语义的数字向量


if __name__ == "__main__":
    build_kb()
