from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unicodedata
from pathlib import Path
from typing import Callable

from pypdf import PdfReader

from omedetou_cards.mineru_markdown import prepare_mineru_markdown
from omedetou_cards.envelope import ExtractionBlock, ExtractionEnvelope
from omedetou_cards.scanned_pdf import PageResult, detect_printed_pages
from omedetou_cards.xmind import prepare_xmind


Runner = Callable[..., subprocess.CompletedProcess]


def _pdf_page_count(source: Path) -> int:
    try:
        return len(PdfReader(source).pages)
    except Exception as exc:
        raise ValueError(f"无法读取 PDF 页数：{source.name}") from exc


def validate_pdf_range(source: Path, start: int | None, end: int | None) -> int:
    source = Path(source)
    total = _pdf_page_count(source)
    if (start is None) != (end is None):
        raise ValueError("PDF 起始页和结束页必须同时填写")
    if start is None:
        return total
    if isinstance(start, bool) or isinstance(end, bool) or start < 1 or end < start:
        raise ValueError("PDF 页码范围无效")
    if end > total:
        raise ValueError(f"PDF 共 {total} 页，不能处理到第 {end} 页")
    return total


def _sha256(source: Path) -> str:
    digest = hashlib.sha256()
    with Path(source).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _readable_pdf_text(source: Path, start: int | None, end: int | None) -> str | None:
    """Use a healthy embedded text layer; scanned/mixed or corrupt PDFs use OCR."""
    try:
        pages = PdfReader(source).pages
        selected = pages[(start or 1) - 1:end]
        texts = [page.extract_text() or "" for page in selected]
        if not texts or any(
            sum(character.isalnum() for character in text) < 40
            or any(character == "\ufffd" or unicodedata.category(character) == "Co"
                   or (unicodedata.category(character) == "Cc" and character not in "\r\n\t")
                   for character in text)
            for text in texts
        ):
            return None
        return "\n\n".join(texts)
    except Exception:
        return None


def _write_json(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
    return path


class OrdinaryPdfAdapter:
    def __init__(self, project_root: Path, runner: Runner = subprocess.run, runtime_root: Path | None = None):
        self.project_root = Path(project_root).resolve()
        self.runtime_root = Path(runtime_root or project_root).resolve()
        self.runner = runner

    def prepare(self, job, source: Path, job_root: Path) -> Path:
        source = Path(source).resolve()
        job_root = Path(job_root).resolve()
        if source.suffix.lower() == ".docx":
            import zipfile
            import xml.etree.ElementTree as ET
            with zipfile.ZipFile(source) as archive:
                info = archive.getinfo("word/document.xml")
                if info.file_size > 32 * 1024 * 1024:
                    raise ValueError("Word 文档解压后过大")
                root = ET.fromstring(archive.read(info))
            namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            markdown = "\n".join("".join(node.itertext()) for node in root.findall(".//w:p", namespace))
            if not markdown.strip():
                raise ValueError("Word 文档中没有可提取的文字，请改用 PDF 或图片")
            envelope = prepare_mineru_markdown(markdown,
                {"title": job.document_title, "type": "ordinary_pdf", "content_fingerprint": _sha256(source)}, "mineru_text")
            return _write_json(job_root / "intermediate.json", envelope.to_dict())
        validate_pdf_range(source, job.pdf_start, job.pdf_end)
        pages = "all" if job.pdf_start is None else f"{job.pdf_start}-{job.pdf_end}"
        content_sha = getattr(job, "source_sha256", None) or _sha256(source)
        native_text = _readable_pdf_text(source, job.pdf_start, job.pdf_end)
        if native_text is not None:
            envelope = prepare_mineru_markdown(native_text,
                {"title": job.document_title, "type": "ordinary_pdf", "content_fingerprint": content_sha}, "mineru_text")
            return _write_json(job_root / "intermediate.json", envelope.to_dict())
        script = self.project_root / "scripts" / "mineru" / "parse-file.ps1"
        arguments = [
            "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
            "-SourcePath", str(source), "-SourceType", "ordinary_pdf", "-Pages", pages,
            "-ContentSha256", content_sha, "-ProjectRoot", str(self.project_root),
            "-OperationalRoot", str(self.runtime_root), "-OutputRoot", str(job_root),
        ]
        result = self.runner(arguments, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "未知错误").strip()
            raise ValueError(f"MinerU 解析失败：{detail}")
        markdown_files = list(job_root.rglob("*.md"))
        if len(markdown_files) != 1:
            raise ValueError(f"MinerU 应输出且只输出一个 Markdown 文件，实际为 {len(markdown_files)} 个")
        markdown = markdown_files[0].read_text(encoding="utf-8")
        envelope = prepare_mineru_markdown(
            markdown,
            {"title": job.document_title, "type": "ordinary_pdf", "content_fingerprint": content_sha},
            "mineru_text",
        )
        return _write_json(job_root / "intermediate.json", envelope.to_dict())


class XMindAdapter:
    def __init__(self, runner: Runner = subprocess.run):
        self.runner = runner

    def prepare(self, job, source: Path, job_root: Path) -> Path:
        job_root = Path(job_root).resolve()
        data = prepare_xmind(Path(source), lesson_path=getattr(job, "xmind_lesson_path", None)).to_dict()
        data["document"] = {"title": job.document_title, "type": "xmind"}
        return _write_json(job_root / "intermediate.json", data)


def _text_content(value) -> list[str]:
    if isinstance(value, dict):
        result = []
        if value.get("type") == "text" and isinstance(value.get("content"), str):
            result.append(value["content"].strip())
        else:
            for child in value.values():
                result.extend(_text_content(child))
        return result
    if isinstance(value, list):
        result = []
        for child in value:
            result.extend(_text_content(child))
        return result
    return []


def _page_results(middle: dict) -> list[PageResult]:
    results = []
    for page in middle.get("pages", []):
        body, footer, header_levels = [], [], []
        for block in page.get("blocks", []):
            texts = [text for text in _text_content(block.get("content", [])) if text]
            combined = "\n".join(texts).strip()
            if not combined:
                continue
            block_type = block.get("type")
            bbox = block.get("bbox") or [0, 0, 0, 0]
            if block_type == "header":
                header_levels.extend(re.findall(r"\bN[1-5]\b", combined, re.IGNORECASE))
            elif block_type == "page_number" or (len(bbox) == 4 and bbox[1] >= 0.85 and re.fullmatch(r"[0-9０-９]{1,4}", combined)):
                footer.append(combined)
            else:
                body.append(combined)
        results.append(PageResult(
            pdf_page=int(page["page_idx"]) + 1,
            text="\n".join(body).strip(),
            footer_candidates=tuple(footer),
            detected_header_level=header_levels[0].upper() if header_levels else None,
        ))
    return results


def _render_pdf_pages(source: Path, pages: range, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for page in pages:
        output_stem = destination / f"pdf-page-{page:04d}"
        result = subprocess.run(
            ["pdftoppm", "-f", str(page), "-l", str(page), "-png", "-singlefile", str(source), str(output_stem)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        if result.returncode != 0:
            raise ValueError(f"扫描页图像生成失败（PDF 第 {page} 页）：{result.stderr.strip()}")


class ScannedPdfAdapter:
    def __init__(self, project_root: Path, runner: Runner = subprocess.run, image_renderer=_render_pdf_pages, runtime_root: Path | None = None):
        self.project_root = Path(project_root).resolve()
        self.runtime_root = Path(runtime_root or project_root).resolve()
        self.runner = runner
        self.image_renderer = image_renderer

    def prepare(self, job, source: Path, job_root: Path) -> Path:
        source = Path(source).resolve()
        job_root = Path(job_root).resolve()
        validate_pdf_range(source, job.pdf_start, job.pdf_end)
        content_sha = getattr(job, "source_sha256", None) or _sha256(source)
        script = self.project_root / "scripts" / "mineru" / "parse-file.ps1"
        arguments = [
            "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
            "-SourcePath", str(source), "-SourceType", "scanned_pdf",
            "-Pages", f"{job.pdf_start}-{job.pdf_end}",
            "-ContentSha256", content_sha, "-OutputFormat", "middle_json",
            "-ProjectRoot", str(self.project_root), "-OperationalRoot", str(self.runtime_root), "-OutputRoot", str(job_root),
        ]
        result = self.runner(arguments, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "未知错误").strip()
            raise ValueError(f"MinerU 扫描解析失败：{detail}")
        middle_files = list((job_root / "output" / "mineru" / "scanned_pdf").rglob("*.json"))
        if len(middle_files) != 1:
            raise ValueError(f"MinerU 应输出且只输出一个 middle JSON，实际为 {len(middle_files)} 个")
        page_results = _page_results(json.loads(middle_files[0].read_text(encoding="utf-8")))
        expected_pages = list(range(job.pdf_start, job.pdf_end + 1))
        if [page.pdf_page for page in page_results] != expected_pages:
            raise ValueError("MinerU 返回的 PDF 页面与请求范围不一致")
        contexts = detect_printed_pages(page_results, job.declared_level)
        image_dir = job_root / "page-images"
        self.image_renderer(source, range(job.pdf_start, job.pdf_end + 1), image_dir)
        blocks = []
        for page, context in zip(page_results, contexts):
            blocks.append(ExtractionBlock(
                "markdown_section", page.text, [f"PDF 第 {page.pdf_page} 页"],
                {
                    "level": context.level,
                    "pdf_page": context.pdf_page,
                    "printed_page": context.printed_page,
                    "page_image_ref": f"page-images/pdf-page-{page.pdf_page:04d}.png",
                    "page_detection": {
                        "status": context.status,
                        "raw_text": context.raw_text,
                        "confidence": None,
                        "issues": list(context.issues),
                    },
                },
            ))
        envelope = ExtractionEnvelope(
            {
                "title": job.document_title, "type": "scanned_pdf",
                "content_fingerprint": f"sha256:{content_sha}", "declared_level": job.declared_level,
                "requested_pdf_pages": {"start": job.pdf_start, "end": job.pdf_end},
            },
            "mineru_ocr", blocks,
        )
        return _write_json(job_root / "intermediate.json", envelope.to_dict())
