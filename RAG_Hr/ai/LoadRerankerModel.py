"""从本机加载 BGE Reranker，进程内只加载一次。"""
"""加载本地精排模型"""


from FlagEmbedding import FlagReranker


MODEL_PATH = r"C:\Models\bge-reranker-large"
_reranker_model = None


def load_rerank_model():
    global _reranker_model
    if _reranker_model is None:
        # 当前没有 CUDA，按老师案例使用 FlagReranker 的 CPU 全精度模式。
        print("加载 BGE Reranker：", MODEL_PATH)
        _reranker_model = FlagReranker(
            model_name_or_path=MODEL_PATH,
            use_fp16=False,
            local_files_only=True,
            devices=["cpu"],
        )
    return _reranker_model
