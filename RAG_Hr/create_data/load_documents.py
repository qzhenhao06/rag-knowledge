"""演示 PDF、Word、Markdown 原文如何加载为 LangChain Document。"""

""" 原始文档加载 """
from pathlib import Path

from docx import Document as WordFile
from docx.table import Table
from docx.text.paragraph import Paragraph
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document


PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "HR_Knowledge_Dataset"
PDF_PATH = DATA_DIR / "01_启程科技员工手册.pdf"
WORD_PATH = DATA_DIR / "02_招聘入职与人事管理SOP.docx"
MD_PATH = DATA_DIR / "03_HR劳动法规与合规参考.md"
EXTRA_PATH = PROJECT_DIR / "datasets" / "source_docs" / "04_启程科技HR业务补充_模拟.md"


def load_word(path=WORD_PATH):
    """按原顺序读取 Word 段落和表格，合成一个 Document。"""
    word_file = WordFile(path)
    lines = []

    # python-docx 保留正文与表格顺序，表格每行用竖线连接单元格。
    for item in word_file.iter_inner_content():
        if isinstance(item, Paragraph):
            text = item.text.strip()
            if text:
                lines.append(text)
        elif isinstance(item, Table):
            lines.append("【表格】")
            for row in item.rows:
                cells = []
                for cell in row.cells:
                    cells.append(cell.text.strip())
                lines.append(" | ".join(cells))

    document = Document(
        page_content="\n".join(lines),
        metadata={"source": str(path), "file_type": "docx", "table_count": len(word_file.tables)},
    )
    return document, word_file


def load_data(path):
    # PDF 按页读取；Word 保留表格；Markdown 保留原始标题。
    if path.suffix.lower() == ".pdf":
        return PyPDFLoader(str(path)).load()
    if path.suffix.lower() == ".docx":
        document, _ = load_word(path)
        return [document]
    if path.suffix.lower() == ".md":
        return TextLoader(str(path), encoding="utf-8").load()
    raise ValueError(f"尚未支持的文件格式：{path}")


def main():
    paths = [PDF_PATH, WORD_PATH, MD_PATH, EXTRA_PATH]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)

        documents = load_data(path)
        if not documents or any(not doc.page_content.strip() for doc in documents):
            raise ValueError(f"文档内容为空：{path}")

        first = documents[0]
        print(path.name, "→", len(documents), "个 Document")
        print("  正文：", first.page_content[:90].replace("\n", " "))
        print("  来源：", first.metadata["source"])
        if path.suffix.lower() == ".pdf":
            print("  首页页码：", first.metadata["page_label"])
        if path.suffix.lower() == ".docx":
            print("  Word 表格数：", first.metadata["table_count"])
            lines = first.page_content.splitlines()
            table_start = lines.index("【表格】")
            print("  表格示例：", lines[table_start + 2][:90])


if __name__ == "__main__":
    main()
