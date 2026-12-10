"""读取模拟 HR 补充源稿，把新增知识合并进现有 CSV。"""

import csv
from pathlib import Path

from langchain_community.document_loaders import TextLoader


PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_PATH = PROJECT_DIR / "datasets" / "source_docs" / "04_启程科技HR业务补充_模拟.md"
CSV_PATH = PROJECT_DIR / "datasets" / "HR知识数据集.csv"


def load_data():
    # TextLoader 读取 Markdown 原文；每个二级标题对应一条模拟知识。
    document = TextLoader(str(SOURCE_PATH), encoding="utf-8").load()[0]
    blocks = document.page_content.split("\n## ")[1:]
    additions = []
    for block in blocks:
        lines = block.strip().splitlines()
        knowledge_id, category, chapter, section = lines[0].split(" | ", 3)
        refs = lines[1].removeprefix("参考现有条目：")
        body = "\n".join(lines[2:]).strip()
        additions.append((knowledge_id, category, chapter, section, refs, body))
    return additions


def merge_data():
    # 先保留现有 CSV 全部字段和值，再追加不重号的新知识。
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        rows = list(reader)

    additions = load_data()
    existing = {row["id"]: row for row in rows}
    new_ids = {item[0] for item in additions}
    if len(new_ids) != len(additions):
        raise ValueError("补充源稿中有重复知识 ID")

    added = 0
    for knowledge_id, category, chapter, section, refs, body in additions:
        for ref in refs.split(","):
            if ref not in existing and ref not in new_ids:
                raise ValueError(f"参考条目不存在：{knowledge_id} → {ref}")

        row = dict.fromkeys(fields, "")
        row.update({
            "id": knowledge_id,
            "category": category,
            "record_type": "FAQ" if category == "模拟员工FAQ" else "小节正文",
            "title": "启程科技 HR 业务补充（模拟）",
            "source": SOURCE_PATH.relative_to(PROJECT_DIR).as_posix(),
            "format": "MD",
            "chapter": chapter,
            "section": section,
            "source_versions": f"T4.5-2026-11-19；参考现有条目 {refs}",
            "verification": "虚构企业模拟流程；未在真实企业实施；非法律依据",
            "include_in_rag": "是",
            # 正文只放具体问题和规则；通用标题与章节保留在 Metadata，减少检索噪声。
            "text": "\n".join([section, body]),
        })
        if knowledge_id in existing:
            if existing[knowledge_id] != row:
                raise ValueError(f"现有知识 ID 内容不同：{knowledge_id}")
            continue
        rows.append(row)
        added += 1

    if added:
        with CSV_PATH.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields, quoting=csv.QUOTE_ALL)
            writer.writeheader()
            writer.writerows(rows)

    print("新增知识：", added)
    print("CSV 总行数：", len(rows))


if __name__ == "__main__":
    merge_data()
