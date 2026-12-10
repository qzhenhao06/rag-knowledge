"""通过百炼 OpenAI 兼容接口加载千问模型。"""

import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI


ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)


def load_model():
    # 从项目 .env 读取配置，API Key 不写入代码或打印结果。
    api_key = os.getenv("DASHSCOPE_API_KEY")
    model_name = os.getenv("LLM_MODEL_NAME")
    base_url = os.getenv("DASHSCOPE_BASE_URL")
    if not api_key:
        raise ValueError(f"请先在 {ENV_PATH} 配置 DASHSCOPE_API_KEY")
    if not model_name or not base_url:
        raise ValueError(f"请检查 {ENV_PATH} 中的模型名称和 Base URL")

    # 沿用 SkillLoop 的直连方式，避免本机代理导致 TLS 握手超时。
    http_client = httpx.Client(trust_env=False, timeout=15)
    return ChatOpenAI(
        api_key=api_key,
        base_url=base_url,
        model=model_name,
        timeout=15,
        max_retries=0,
        http_client=http_client,
    )


def load_local_model():
    # ChatOllama 使用 Ollama 服务根地址，不带 OpenAI 兼容接口的 /v1。
    base_url = os.getenv("OLLAMA_BASE_URL")
    model_name = os.getenv("OLLAMA_MODEL_NAME")
    if not base_url or not model_name:
        raise ValueError(f"请检查 {ENV_PATH} 中的 Ollama 地址和模型名称")
    # 本机系统代理会拦截 127.0.0.1 请求，直连 Ollama 服务。
    return ChatOllama(
        model=model_name,
        base_url=base_url,
        reasoning=False,
        client_kwargs={"trust_env": False})
