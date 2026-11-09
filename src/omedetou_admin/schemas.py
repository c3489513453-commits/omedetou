from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ImportResult(BaseModel):
    imported: int
    issues: int
    conflicts: int
    batch_id: int | None = None


class CardDetail(BaseModel):
    id: str
    workflow_status: str
    version_number: int
    draft_payload: dict[str, Any]
    published_payload: dict[str, Any] | None
    issues: list[dict[str, Any]] = []


class DraftUpdate(BaseModel):
    payload: dict[str, Any]
    expected_version: int


class AudioGenerateRequest(BaseModel):
    scope: str
    asset_ids: list[int] = Field(min_length=1)
    import_batch_id: int | None = None


class AudioVoiceRequest(BaseModel):
    style_id: int = Field(ge=0)


class AudioVersionRequest(BaseModel):
    expected_version: int = Field(ge=1)


class AudioOverrideRequest(AudioVersionRequest):
    text: str = Field(min_length=1, max_length=2000)


class AudioRejectRequest(AudioVersionRequest):
    reason: str = Field(min_length=1, max_length=500)


class UsageCardDraft(BaseModel):
    usage_index: int = Field(ge=0)
    grammar: str = Field(min_length=1)
    reading: str = Field(min_length=1)
    variants: list[str]
    usage: dict[str, Any]

    @field_validator("usage")
    @classmethod
    def validate_usage_shape(cls, usage: dict[str, Any]) -> dict[str, Any]:
        required = {"meaning", "connection", "collocations", "example", "notes"}
        if not required.issubset(usage):
            raise ValueError("用法缺少必需字段")
        if not isinstance(usage["collocations"], list) or not all(isinstance(item, str) for item in usage["collocations"]):
            raise ValueError("固定搭配必须是字符串列表")
        example = usage["example"]
        if not isinstance(example, dict):
            raise ValueError("例句必须是对象")
        if not {"ja", "reading", "zh", "highlights"}.issubset(example):
            raise ValueError("例句缺少必需字段")
        if not isinstance(example["highlights"], list) or not all(isinstance(item, dict) for item in example["highlights"]):
            raise ValueError("例句高亮必须是对象列表")
        return usage


class SplitDraftUpdate(BaseModel):
    expected_version: int
    cards: list[UsageCardDraft] = Field(min_length=1)
    source: dict[str, Any] | None = None


class ProcessingJobCreate(BaseModel):
    source_file_id: int
    document_title: str
    auto_complete: bool = False
    book_title: str | None = None
    textbook_id: str | None = None
    coverage_levels: list[Literal["N1", "N2", "N3", "N4", "N5"]] = Field(default_factory=list, max_length=5)
    document_type: Literal["ordinary_pdf", "scanned_pdf", "xmind"]
    pdf_start: int | None = None
    pdf_end: int | None = None
    declared_level: Literal["N1", "N2", "N3", "N4", "N5"] | None = None
    xmind_lesson_path: list[str] | None = None

    @model_validator(mode="after")
    def validate_source_fields(self):
        self.coverage_levels = list(dict.fromkeys(self.coverage_levels))
        self.document_title = self.document_title.strip()
        if self.book_title is not None and not self.book_title.strip():
            raise ValueError("教材名称不能为空")
        self.book_title = self.book_title.strip() if self.book_title is not None else self.document_title
        if not self.document_title:
            raise ValueError("资料标题不能为空")
        if (self.pdf_start is None) != (self.pdf_end is None):
            raise ValueError("PDF 起止页必须同时填写")
        if self.pdf_start is not None and (self.pdf_start < 1 or self.pdf_end < self.pdf_start):
            raise ValueError("PDF 页码范围无效")
        if self.document_type == "scanned_pdf" and (
            self.pdf_start is None or self.pdf_end is None or self.declared_level is None
        ):
            raise ValueError("扫描 PDF 必须填写起止页和 N 等级")
        if self.document_type == "ordinary_pdf" and self.declared_level is not None:
            raise ValueError("普通 PDF 不填写 N 等级")
        if self.document_type == "xmind" and (
            self.pdf_start is not None or self.pdf_end is not None or self.declared_level is not None
        ):
            raise ValueError("XMind 不填写 PDF 页码或 N 等级")
        if self.document_type == "xmind":
            if not self.xmind_lesson_path and self.textbook_id:
                return self
            if not self.xmind_lesson_path or any(not item.strip() for item in self.xmind_lesson_path):
                raise ValueError("XMind 必须选择课次")
            self.xmind_lesson_path = [item.strip() for item in self.xmind_lesson_path]
        elif self.xmind_lesson_path is not None:
            raise ValueError("只有 XMind 可以填写课次路径")
        return self


class ProcessingJobView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    auto_complete: bool = False
    full_workflow: dict[str, Any] | None = None
    source_file_id: int
    status: str
    document_type: str
    document_title: str
    book_title: str | None
    textbook_id: str | None = None
    coverage_levels: list[str] | None = None
    pdf_start: int | None
    pdf_end: int | None
    declared_level: str | None
    xmind_lesson_path: list[str] | None
    pipeline_version: str
    last_safe_stage: str | None
    error_summary: str | None
    artifact_paths: dict[str, Any]
    result_summary: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ProcessingJobList(BaseModel):
    items: list[ProcessingJobView]
    total: int


class ProcessingJobCreated(BaseModel):
    job: ProcessingJobView
    reused: bool


class SourceUploadView(BaseModel):
    id: int
    filename: str
    stored_path: str
    sha256: str
    media_type: str
    size_bytes: int
    reused: bool
