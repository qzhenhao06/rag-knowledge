"""HR RAG：混合检索 → 精排 → 历史与资料 Prompt → 千问回答。"""

import sys
from pathlib import Path

import openai
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough


PROJECT_DIR = Path(__file__).resolve().parents[2]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from ai.HybridRetriever import hybrid_search
from ai.LoadModel import load_local_model, load_model
from ai.Reranker import rerank


class CloudModelUnavailable(Exception):
    """云端额度不足或空回复，可尝试本地模型。"""


def cloud_stream(prompt):
    """只向 LCEL 交付有正文的模型块，确保首次有效输出前可以兜底。"""
    #started用来记录云端模型是否已经产生有效征文
    started = False
    try:
        for chunk in load_model().stream(prompt):
            if chunk.content:
                if not started:
                    print("  生成模型：云端 Qwen")
                started = True
                yield chunk
        if not started:
            raise CloudModelUnavailable("云端模型没有生成正文")
    except openai.BadRequestError as error:
        # 百炼欠费可能返回 HTTP 400 Arrearage；普通参数错误不触发兜底。
        detail = str(error).lower()
        if any(word in detail for word in ("arrearage", "quota", "throttl", "insufficient balance", "余额")):
            print("  云端模型额度或限流，尝试本地模型")
            raise CloudModelUnavailable("云端额度或限流") from error
        print("  云端模型请求配置错误：BadRequestError")
        raise
    except (openai.AuthenticationError, openai.PermissionDeniedError):
        print("  云端模型认证或权限错误，请检查配置")
        raise
    except (openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError) as error:
        print("  云端模型连接、限流或服务异常：", type(error).__name__)
        raise


def local_stream(prompt):
    """云端首次有效输出前失败时，沿用同一份 Prompt 调用本地 Ollama。"""
    print("  生成模型：本地 Ollama")
    for chunk in load_local_model().stream(prompt):
        if chunk.content:
            yield chunk


def format_history(history):
    """将数据库中的 role/content 历史聊天消息整理为模型的字符串。
    整理历史对话，接受历史列表（让模型知道聊过什么理解问题的追问）
    """
    if not history:
        return "暂无历史对话"
    lines = []
    for record in history:
        role = "用户" if record["role"] == "user" else "助手"
        lines.append(f"{role}：{record['content']}")
    return "\n".join(lines)


def format_context(docs):
    """将精排后的 Document 正文与来源信息合成 Context。
    把Top3知识资料整理成字符串
    """
    parts = []
    for number, doc in enumerate(docs, start=1):
        metadata = doc.metadata
        chapter = metadata.get("section") or metadata.get("chapter", "")
        print(f"  精排资料 {number}：{metadata.get('chunk_id', '')}｜{chapter}｜{metadata.get('source', '')}")

        #整理资料正文、来源、章节等
        part = f"[资料{number}]\n类型：{metadata.get('category', '')}\n来源：{metadata.get('source', '')}\n章节：{chapter}\n"
        if metadata.get("law_names"):
            part += f"法规名称：{metadata['law_names']}\n"
        if metadata.get("article_refs"):
            part += f"法条：{metadata['article_refs']}\n"
        if metadata.get("official_sources"):
            part += f"官方来源：{metadata['official_sources']}\n"
        if metadata.get("verification"):
            part += f"核验状态：{metadata['verification']}\n"
        part += f"正文：{doc.page_content}"
        parts.append(part)
    #通过 来把三个资料块整合成一个context字符串
    return "\n\n".join(parts)


def prepare_prompt(data):
    """RRF Top 10 → Reranker Top 3 → Prompt 所需字典。
    执行精排并整理 prompt 参数
    """
    question = data["question"]
    docs = data["context"]
    history = data["history"]
    top_docs = rerank(question, docs, top_k=3)
    context = format_context(top_docs)
    print("  Context 字数：", len(context))
    return {"context": context, "history": history, "question": question}


def build_chain(history=None):
    """按案例的 LCEL 写法串联检索、精排、Prompt 和千问。
    使用LCEL连接真个RAG
    """

    history_text = format_history(history)
    template = """你是虚构企业“启程科技”的 HR 知识助手。
请只根据与问题直接相关的参考资料回答，不能编造公司规章、招聘审批路径或具体数值。
区分模拟企业制度与国家法规参考；企业制度不能当作国家法律。
历史对话仅用于理解当前问题；公司制度和法律结论仍须以本轮检索资料为依据。
如果资料没有直接答案或条件不足，请说“知识库中没有足够信息，无法确认”，不要用常识猜测。
涉及劳动法规时，按“结论、法规条款、核验提示、来源”回答，不自行扩大适用范围。核验提示必须写明：“资料只核对了所保存官方来源页；实际使用前还需复核法规现行版本和适用地方规则。”待核验信息不作确定的法律结论。
回答末尾列出实际使用的来源文件和章节；没有可用依据时无需列来源。
不得输出知识库中不存在的个人工资、员工身份等隐私信息。

历史对话：
{history}

参考资料：
{context}

用户问题：{question}
回答："""
    prompt = PromptTemplate(input_variables=[
        "context", "history", "question"], template=template)
    # with_fallbacks 仅包住模型；检索、精排和数据库异常不会误触发兜底。
    # 当前 LangChain 在第一块输出之后不会切换备用流。
    llm = RunnableLambda(cloud_stream).with_fallbacks(
        [RunnableLambda(local_stream)],
        exceptions_to_handle=(
            CloudModelUnavailable,
            openai.APIConnectionError,
            openai.RateLimitError,
            openai.InternalServerError,
        ),
    )

    # 并行准备 RRF 检索结果和原问题；精排只在后续转换步骤执行一次。
    chain = (
        RunnableParallel({
            "context": RunnableLambda(hybrid_search),
            "history": RunnableLambda(lambda _: history_text),
            "question": RunnablePassthrough(),
        })
        | RunnableLambda(prepare_prompt)
        | prompt
        | llm
        | StrOutputParser()
    )
    return chain


def chat(question, history=None):
    """LCEL invoke：返回完整回答字符串。
    调用RAG返回完整答案
    """
    return str(build_chain(history).invoke(question))


def chat_stream(question, history=None):
    """LCEL stream：逐段返回字符串，不添加 SSE 格式。"""
    for chunk in build_chain(history).stream(question):
        if chunk:
            yield str(chunk)


def main():
    questions = [
        "启程科技员工忘记打卡怎么办？",
        "新增招聘岗位需要经过哪些审批？",
        "两年劳动合同的试用期最多多久？",
        "启程科技 2026 年年终奖每人发多少元？",
    ]
    for question in questions:
        print("\n用户问题：", question)
        try:
            answer = chat(question)
            print("千问回答：", answer)
        except ValueError as error:
            print("千问调用未执行：", error)


if __name__ == "__main__":
    main()
