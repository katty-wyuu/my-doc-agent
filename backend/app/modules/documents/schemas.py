import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

BLOCKS = {
    "paragraph",
    "heading",
    "blockquote",
    "bulletList",
    "orderedList",
    "listItem",
    "codeBlock",
    "horizontalRule",
    "image",
}
NODES = BLOCKS | {"doc", "text", "hardBreak"}
MARKS = {"bold", "italic", "strike", "code", "underline", "link"}


def validate_content(content: dict) -> dict:
    ids: set[str] = set()
    count = 0

    def visit(node, depth=0):
        nonlocal count
        count += 1
        if depth > 30 or count > 10000 or not isinstance(node, dict):
            raise ValueError("文档结构过于复杂")
        kind = node.get("type")
        if kind not in NODES or (depth == 0 and kind != "doc") or (depth > 0 and kind == "doc"):
            raise ValueError("不支持的文档节点")
        attrs = node.get("attrs", {})
        if not isinstance(attrs, dict):
            raise ValueError("无效节点属性")
        if kind in BLOCKS:
            block_id = attrs.get("id")
            if (
                not isinstance(block_id, str)
                or not block_id
                or len(block_id) > 100
                or block_id in ids
            ):
                raise ValueError("块 ID 必须存在且唯一")
            ids.add(block_id)
        if kind == "image" and not re.fullmatch(r"/api/files/[0-9a-f-]{36}", attrs.get("src", "")):
            raise ValueError("图片必须由本系统上传")
        if kind == "heading" and attrs.get("level", 1) not in (1, 2, 3):
            raise ValueError("标题层级无效")
        for mark in node.get("marks", []):
            if mark.get("type") not in MARKS:
                raise ValueError("不支持的文本格式")
            if mark.get("type") == "link":
                href = mark.get("attrs", {}).get("href", "")
                if not re.match(r"^(https?://|mailto:)", href, re.I):
                    raise ValueError("链接地址不安全")
        if kind == "text" and not isinstance(node.get("text"), str):
            raise ValueError("文本节点无效")
        children = node.get("content", [])
        if not isinstance(children, list):
            raise ValueError("节点内容无效")
        for child in children:
            visit(child, depth + 1)

    import json

    if len(json.dumps(content, ensure_ascii=False).encode()) > 1_000_000:
        raise ValueError("文档超过 1MB 限制")
    visit(content)
    return content


def plain_text(node: dict) -> str:
    if node.get("type") == "text":
        return node.get("text", "")
    separator = (
        "\n" if node.get("type") in {"doc", "bulletList", "orderedList", "blockquote"} else ""
    )
    return separator.join(plain_text(child) for child in node.get("content", []))


class DocumentCreate(BaseModel):
    title: str = Field(default="无标题文档", min_length=1, max_length=200)


class DocumentUpdate(DocumentCreate):
    version: int = Field(ge=1)
    content: dict
    _validate = field_validator("content")(validate_content)


class DocumentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    version: int
    updated_at: datetime
    created_at: datetime
    plain_text: str


class DocumentOut(DocumentSummary):
    content: dict
    schema_version: int
