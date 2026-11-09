from dataclasses import dataclass
import re


LEVELS = {"N1", "N2", "N3", "N4", "N5"}


@dataclass(frozen=True)
class PageResult:
    pdf_page: int
    text: str
    footer_candidates: tuple[str, ...]
    detected_header_level: str | None = None


@dataclass(frozen=True)
class PageContext:
    pdf_page: int
    printed_page: int | None
    level: str
    status: str
    raw_text: str | None
    issues: tuple[str, ...]


def _candidate_number(values: tuple[str, ...]) -> tuple[int | None, str | None]:
    for value in values:
        match = re.fullmatch(r"\s*([0-9０-９]{1,4})\s*", value)
        if match:
            raw = match.group(1).translate(str.maketrans("０１２３４５６７８９", "0123456789"))
            number = int(raw)
            if number > 0:
                return number, value.strip()
    return None, None


def detect_printed_pages(page_results: list[PageResult], declared_level: str) -> list[PageContext]:
    if declared_level not in LEVELS:
        raise ValueError("扫描 PDF 必须填写 N1-N5 等级")
    detected = [_candidate_number(page.footer_candidates) for page in page_results]
    values = [item[0] for item in detected]
    statuses = ["detected" if value is not None else "unresolved" for value in values]
    issues: list[list[str]] = [[] for _ in page_results]

    def replace_outlier(index: int, expected: int) -> None:
        observed = values[index]
        if observed is not None and observed != expected:
            values[index] = expected
            statuses[index] = "inferred"
            issues[index].append(
                f"页码 OCR 识别为 {observed}，与相邻连续页不一致；按连续性修正为 {expected}，必须人工复核。"
            )

    if len(values) >= 3:
        if values[1] is not None and values[2] == values[1] + 1:
            replace_outlier(0, values[1] - 1)
        if values[-2] is not None and values[-3] == values[-2] - 1:
            replace_outlier(len(values) - 1, values[-2] + 1)
        for index in range(1, len(values) - 1):
            if values[index - 1] is not None and values[index + 1] == values[index - 1] + 2:
                replace_outlier(index, values[index - 1] + 1)

    for index in range(1, len(values) - 1):
        if values[index] is None and values[index - 1] is not None and values[index + 1] == values[index - 1] + 2:
            values[index] = values[index - 1] + 1
            statuses[index] = "inferred"
            issues[index].append(
                f"整页 OCR 未输出 page_number 文字；根据相邻教材页 {values[index - 1]} 和 {values[index + 1]} 推导为 {values[index]}，必须人工复核。"
            )

    contexts = []
    for index, page in enumerate(page_results):
        if values[index] is None:
            issues[index].append("教材印刷页码未识别，需人工核验。")
        if page.detected_header_level in LEVELS and page.detected_header_level != declared_level:
            issues[index].append(
                f"页眉 OCR 显示 {page.detected_header_level}，与用户声明的 {declared_level} 冲突；当前按用户声明保留 {declared_level}。"
            )
        contexts.append(PageContext(
            page.pdf_page, values[index], declared_level, statuses[index],
            detected[index][1] if statuses[index] == "detected" else None,
            tuple(issues[index]),
        ))
    return contexts
