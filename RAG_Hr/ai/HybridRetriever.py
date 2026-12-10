"""从同一批 Chroma Chunk 做向量检索、BM25 检索和 RRF 融合。"""

import sys
from pathlib import Path

import jieba
from langchain_core.documents import Document
from rank_bm25 import BM25Okapi


PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from ai.LoadChroma import load_chroma_conn


STOP_WORDS = {"的", "了", "是", "在", "吗", "呢", "啊", "请问"}
_bm25_cache = {"docs": None, "bm25": None}


def _tokenize(text):
    """jieba 中文分词；查询和知识正文使用同一规则。"""
    words = []
    for word in jieba.cut(text):
        word = word.strip()
        #排除纯标点符号
        if word and word not in STOP_WORDS and any(char.isalnum() for char in word):
            words.append(word)
    return words


def _build_bm25_index():
    """首次从正式 Chroma 读取全部 Chunk，之后复用内存索引。
    读取全部 Chunk
    """
    if _bm25_cache["bm25"] is not None:
        return _bm25_cache["docs"], _bm25_cache["bm25"]

    vector_db = load_chroma_conn()
    data = vector_db.get(include=["documents", "metadatas"])
    ids = data["ids"]
    texts = data["documents"]
    metadatas = data["metadatas"]
    if not (len(ids) == len(texts) == len(metadatas)):
        raise ValueError("Chroma 的 ID、正文和 Metadata 数量不一致")

    docs = []
    for chunk_id, text, metadata in zip(ids, texts, metadatas):
        if not metadata or metadata.get("chunk_id") != chunk_id:
            raise ValueError(f"Chroma Chunk 缺少或不匹配 chunk_id：{chunk_id}")
        docs.append(Document(page_content=text, metadata=metadata, id=chunk_id))

    if not docs:
        return [], None
    # 只对 Chroma 中的正式正文分词，不重新解析 PDF、Word 或 CSV。
    tokenized_corpus = [_tokenize(doc.page_content) for doc in docs]
    bm25 = BM25Okapi(tokenized_corpus)
    _bm25_cache["docs"] = docs
    _bm25_cache["bm25"] = bm25
    print("BM25 索引构建完成：", len(docs), "个 Chunk")
    return docs, bm25


def _rrf_fusion(vector_docs, bm25_docs, k=60):
    """按 chunk_id 合并两路排名，累计 1/(k+rank)。"""
    score_map = {}
    doc_map = {}
    for rankings in (vector_docs, bm25_docs):
        for rank, doc in enumerate(rankings, start=1):
            chunk_id = doc.metadata.get("chunk_id")
            if not chunk_id:
                raise ValueError("检索结果缺少 chunk_id，无法安全去重")
            score_map[chunk_id] = score_map.get(chunk_id, 0) + 1 / (k + rank)
            doc_map[chunk_id] = doc

    sorted_ids = sorted(score_map, key=score_map.get, reverse=True)
    return [doc_map[chunk_id] for chunk_id in sorted_ids]


def hybrid_search(question, vector_k=10, bm25_k=10, top_k=10):
    """问题 → 向量 Top K + BM25 Top K → RRF Top K Document。
    执行向量检索
    """
    vector_db = load_chroma_conn()
    vector_docs = vector_db.similarity_search(question, k=vector_k)

    docs, bm25 = _build_bm25_index()
    bm25_docs = []
    if bm25 is not None:
        scores = bm25.get_scores(_tokenize(question))
        indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        for index in indices:
            if scores[index] <= 0 or len(bm25_docs) >= bm25_k:
                break
            bm25_docs.append(docs[index])

    fused_docs = _rrf_fusion(vector_docs, bm25_docs)
    print("  向量 Top", vector_k, "：", [doc.metadata["chunk_id"] for doc in vector_docs])
    print("  BM25 Top", bm25_k, "：", [doc.metadata["chunk_id"] for doc in bm25_docs])
    print("  RRF Top", top_k, "：", [doc.metadata["chunk_id"] for doc in fused_docs[:top_k]])
    return fused_docs[:top_k]


def main():
    questions = [
        "员工忘记打卡怎么办？",
        "员工不认可绩效评价，怎么申诉？",
        "紧急招聘时审批人不在，可以先发布岗位吗？",
        "主管口头通知调岗，可以直接修改工资吗？",
    ]
    for question in questions:
        print("\n问题：", question)
        results = hybrid_search(question)
        for number, doc in enumerate(results, start=1):
            print(number, doc.metadata["chunk_id"], doc.metadata["section"] or doc.metadata["chapter"])
            print("  ", doc.page_content[:120].replace("\n", " "))


if __name__ == "__main__":
    main()
