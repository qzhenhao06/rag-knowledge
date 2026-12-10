"""加载本机已有的中文 Embedding 模型。
"""

from langchain_huggingface import HuggingFaceEmbeddings


MODEL_NAME = "thenlper/gte-small-zh"
MODEL_PATH = r"C:\Models\gte-small-zh"


def load_embedding_model():
    # HuggingFaceEmbeddings 离线加载本地模型；当前机器使用 CPU。
    return HuggingFaceEmbeddings(
        model_name=MODEL_PATH,
        model_kwargs={"device": "cpu", "local_files_only": True},
    )
