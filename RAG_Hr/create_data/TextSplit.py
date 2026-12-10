"""从 HR 知识 CSV 创建 Document，按需切分为 Chunk。"""

import csv
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


CSV_PATH = Path(__file__).resolve().parent.parent / "datasets" / "HR知识数据集.csv"


def load_data():
    """读取有效知识，返回 CSV 总行数和 Document 列表。
    CSV 转换为 Document"""
    # csv 读取知识表；正文放入 Document，其他字段保留为 Metadata。
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    # 每个有效知识一行，转为 Document。（晒啊徐娜有效甚知识）
    documents = []
    for row in rows:
        if row["include_in_rag"].strip() != "是":
            continue

        # 提取正文和 metadata
        text = row["text"].strip()
        if not text:
            raise ValueError(f"知识正文为空：{row['id']}")

        metadata = {}
        for name, value in row.items():
            if name not in ("text", "include_in_rag"):
                metadata[name] = value.strip()
        #创建document
        documents.append(Document(page_content=text, metadata=metadata))

    return len(rows), documents



# 创建 LangChain 递归字符切分器
# 短知识、表格行和法规单元保留完整
# 对其他长知识执行 split_documents()
def split_data(documents):
    """短知识、表格行和法规保持完整；其他长正文按段落切分。"""
    # RecursiveCharacterTextSplitter 先按段落切；300 是块大小，50 是重叠长度。
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", "；", "，", ""],
        length_function=len,
        #尽量包流用于切分的标点或分隔符
        keep_separator=True,
        #切分是不自动去掉每块首尾的空白
        strip_whitespace=False,
    )

    chunks = []
    for document in documents:
        text = document.page_content
        metadata = document.metadata

        # 表格行、法规及只略超长的完整章节不拆，避免破坏字段或条款关系。
        keep_whole = len(text) <= 300

        # 两个特殊机制
        if metadata["table_id"] or metadata["category"] == "国家法规参考":
            keep_whole = True
        if metadata["record_type"] == "章节正文" and len(text) <= 350:
            keep_whole = True

        # 正常切分
        if keep_whole:
            chunks.append(document)
        else:
            parts = splitter.split_documents([document])
            chunks.extend(parts)
            print("长正文切分：", metadata["section"], "→", len(parts), "个 Chunk")

    return chunks


def main():
    row_count, documents = load_data()
    chunks = split_data(documents)

    if not chunks or any(not chunk.page_content.strip() or not chunk.metadata["source"] for chunk in chunks):
        raise ValueError("Chunk 正文或来源为空")

    print("CSV 原始行数：", row_count)
    print("有效知识 / Document：", len(documents))
    print("Chunk：", len(chunks))
    print("最短 / 最长：", min(len(chunk.page_content) for chunk in chunks),
          "/", max(len(chunk.page_content) for chunk in chunks))

    for chunk in chunks:
        if chunk.metadata["table_id"]:
            print("表格示例：", chunk.page_content[:100].replace("\n", " "))
            print("  来源 / 章节 / 表格字段：", chunk.metadata["source"],
                  chunk.metadata["section"], chunk.metadata["table_fields"])
            break

    for chunk in chunks:
        if chunk.metadata["category"] == "国家法规参考" and chunk.metadata["article_refs"]:
            print("法规示例：", chunk.page_content[:100].replace("\n", " "))
            print("  来源 / 法条 / 官方来源：", chunk.metadata["source"],
                  chunk.metadata["article_refs"], chunk.metadata["official_sources"])
            break


if __name__ == "__main__":
    main()
