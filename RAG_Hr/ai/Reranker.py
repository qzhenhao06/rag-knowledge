"""对混合检索返回的 Chunk 使用 BGE Reranker 精排。"""

import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from ai.HybridRetriever import hybrid_search
from ai.LoadRerankerModel import load_rerank_model


def rerank(question, docs, top_k=3):
    """str + list[Document] → 按相关性排序的 list[Document]。"""
    if not docs:
        return []

    # 每个问题与 Chunk 正文组成一对，交给 FlagReranker 评分。
    #组成pairs
    pairs = []
    for doc in docs:
        pairs.append([question, doc.page_content])
    #模型评分
    scores = load_rerank_model().compute_score(pairs, batch_size=1)
    if not hasattr(scores, "__len__"):
        scores = [scores]
    if len(scores) != len(docs):
        raise ValueError("Reranker 得分数与 Chunk 数不一致")

    print("RRF 排名与精排得分：")
    for rank, (doc, score) in enumerate(zip(docs, scores), start=1):
        print(rank, doc.metadata["chunk_id"], round(float(score), 4))

    # 按得分排序，取前 top_k 个 Chunk。
    ranked = sorted(zip(docs, scores), key=lambda item: float(item[1]), reverse=True)
    print("Reranker Top", top_k, "：")
    for rank, (doc, score) in enumerate(ranked[:top_k], start=1):
        print(rank, doc.metadata["chunk_id"], round(float(score), 4))
    return [doc for doc, score in ranked[:top_k]]


def main():
    questions = [
        "员工不认可绩效评价，怎么申诉？",
        "员工忘记打卡怎么办？",
        "紧急招聘时审批人不在，可以先发布岗位吗？",
    ]
    for question in questions:
        print("\n问题：", question)
        docs = hybrid_search(question)
        results = rerank(question, docs)
        print("最终章节：", [doc.metadata["section"] or doc.metadata["chapter"] for doc in results])


if __name__ == "__main__":
    main()
