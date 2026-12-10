"""加载已持久化的 HR ChromaDB，并做简单相似度检索。"""

"""连接ChromaDB"""

import sys
from pathlib import Path

from langchain_chroma import Chroma


PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from ai.LoadEmbeddingModel import load_embedding_model


CHROMA_PATH = PROJECT_DIR / "chroma_db"
COLLECTION_NAME = "hr_rag"


def load_chroma_conn():
    # 用建库时的同一个 Embedding 模型加载本地 Chroma 集合。
    return Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=str(CHROMA_PATH),
        embedding_function=load_embedding_model(),
    )


def main():
    vector_db = load_chroma_conn()
    print("已加载知识数：", len(vector_db.get(include=[])["ids"]))

    questions = [
        "启程科技员工忘记打卡怎么办？",
        "新增招聘岗位需要经过哪些审批？",
        "两年劳动合同的试用期最多多久？",
    ]
    for question in questions:
        print("\n问题：", question)
        # similarity_search 将问题向量化，再返回最相近的三个 Chunk。
        results = vector_db.similarity_search(question, k=3)
        for number, document in enumerate(results, start=1):
            print(f"结果 {number}：", document.page_content[:180].replace("\n", " "))
            print("  来源：", document.metadata["source"])
            print("  章节：", document.metadata["section"] or document.metadata["chapter"])
            if document.metadata["article_refs"]:
                print("  法条：", document.metadata["article_refs"])


if __name__ == "__main__":
    main()
