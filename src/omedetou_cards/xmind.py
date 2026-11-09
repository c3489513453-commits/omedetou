import json
import re
import zipfile
from pathlib import Path

from .envelope import ExtractionBlock, ExtractionEnvelope


IGNORED_BRANCH_MARKERS = ("变形表", "活用表", "动词变形", "形容词变形")
LESSON_TITLE = re.compile(r"^第[0-9０-９一二三四五六七八九十百零〇两]+课(?:\b|\s|$)")


def _children(topic: dict) -> list[dict]:
    children = topic.get("children", {})
    result: list[dict] = []
    for group in children.values():
        if isinstance(group, list):
            result.extend(item for item in group if isinstance(item, dict))
    return result


def _load_sheets(path: Path) -> list[dict]:
    path = Path(path)
    with zipfile.ZipFile(path) as archive:
        try:
            content = json.loads(archive.read("content.json").decode("utf-8"))
        except KeyError as exc:
            raise ValueError("XMind archive does not contain content.json") from exc
    return content if isinstance(content, list) else [content]


def _lesson_topic_count(topic: dict) -> int:
    return sum(
        1 for child in _children(topic)
        if not any(marker in str(child.get("title", "")) for marker in IGNORED_BRANCH_MARKERS)
    )


def list_xmind_lessons(path: Path) -> list[dict]:
    lessons: list[dict] = []

    def visit(topic: dict, parent_path: list[str]) -> None:
        title = str(topic.get("title", "")).strip()
        if not title:
            return
        current_path = [*parent_path, title]
        if LESSON_TITLE.match(title):
            lessons.append({"title": title, "path": current_path, "topic_count": _lesson_topic_count(topic)})
            return
        for child in _children(topic):
            visit(child, current_path)

    for sheet in _load_sheets(Path(path)):
        root = sheet.get("rootTopic") if isinstance(sheet, dict) else None
        if isinstance(root, dict):
            visit(root, [])
    return lessons


def prepare_xmind(path: Path, lesson_path: list[str] | None = None) -> ExtractionEnvelope:
    path = Path(path)
    sheets = _load_sheets(path)

    blocks: list[ExtractionBlock] = []
    warnings: list[str] = []

    def visit(topic: dict, parent_path: list[str]) -> None:
        title = str(topic.get("title", "")).strip()
        if not title:
            warnings.append("发现无标题的 XMind 节点，已忽略。")
            return
        if any(marker in title for marker in IGNORED_BRANCH_MARKERS):
            return
        current_path = [*parent_path, title]
        blocks.append(ExtractionBlock("xmind_topic", title, current_path))
        for child in _children(topic):
            visit(child, current_path)

    selected = False
    for sheet in sheets:
        root = sheet.get("rootTopic") if isinstance(sheet, dict) else None
        if isinstance(root, dict):
            if lesson_path:
                def find(topic: dict, parent_path: list[str]) -> None:
                    nonlocal selected
                    title = str(topic.get("title", "")).strip()
                    current_path = [*parent_path, title]
                    if current_path == lesson_path:
                        visit(topic, parent_path)
                        selected = True
                        return
                    if lesson_path[:len(current_path)] == current_path:
                        for child in _children(topic):
                            find(child, current_path)
                find(root, [])
            else:
                visit(root, [])
        else:
            warnings.append("发现没有 rootTopic 的 XMind 工作表。")

    if lesson_path and not selected:
        raise ValueError("XMind 中找不到所选课次")
    if not blocks:
        raise ValueError("XMind contains no readable topics")
    document = {"title": path.stem, "type": "xmind"}
    return ExtractionEnvelope(document, "xmind_tree", blocks, warnings)
