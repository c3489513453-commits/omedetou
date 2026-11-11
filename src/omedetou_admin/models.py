from __future__ import annotations

import enum
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Enum, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class WorkflowStatus(str, enum.Enum):
    PENDING_REVIEW = "pending_review"
    HAS_ISSUES = "has_issues"
    EDITED_PENDING_CONFIRMATION = "edited_pending_confirmation"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    PROCESSING_FAILED = "processing_failed"


class JobStatus(str, enum.Enum):
    QUEUED = "queued"
    PARSING = "parsing"
    GENERATING = "generating"
    VALIDATING = "validating"
    WAITING_REVIEW = "waiting_review"
    COMPLETED = "completed"
    FAILED = "failed"


class AudioAssetStatus(str, enum.Enum):
    PENDING = "pending"
    QUEUED = "queued"
    GENERATING = "generating"
    GENERATED = "generated"
    APPROVED = "approved"
    PUBLISHED = "published"
    FAILED = "failed"
    STALE = "stale"
    ARCHIVED = "archived"


class AudioJobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AudioJobItemStatus(str, enum.Enum):
    QUEUED = "queued"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SourceFile(Base):
    __tablename__ = "source_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String(512))
    stored_path: Mapped[str] = mapped_column(String(1024))
    sha256: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    media_type: Mapped[str] = mapped_column(String(32), index=True)
    size_bytes: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    batches: Mapped[list["ImportBatch"]] = relationship(back_populates="source_file")


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String(512))
    kind: Mapped[str] = mapped_column(String(32), index=True)
    source_file_id: Mapped[int | None] = mapped_column(ForeignKey("source_files.id"), nullable=True, index=True)
    processing_job_id: Mapped[int | None] = mapped_column(ForeignKey("processing_jobs.id"), nullable=True, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    source_file: Mapped[SourceFile | None] = relationship(back_populates="batches")
    cards: Mapped[list["Card"]] = relationship(back_populates="import_batch")


class Card(Base):
    __tablename__ = "cards"

    id: Mapped[str] = mapped_column(String(17), primary_key=True)
    workflow_status: Mapped[WorkflowStatus] = mapped_column(Enum(WorkflowStatus), index=True)
    original_payload: Mapped[dict] = mapped_column(JSON)
    draft_payload: Mapped[dict] = mapped_column(JSON)
    published_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    source_file_id: Mapped[int | None] = mapped_column(ForeignKey("source_files.id"), nullable=True)
    import_batch_id: Mapped[int | None] = mapped_column(ForeignKey("import_batches.id"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    versions: Mapped[list["CardVersion"]] = relationship(back_populates="card", cascade="all, delete-orphan")
    issues: Mapped[list["ReviewIssue"]] = relationship(back_populates="card", cascade="all, delete-orphan")
    import_batch: Mapped[ImportBatch | None] = relationship(back_populates="cards")


class CardVersion(Base):
    __tablename__ = "card_versions"
    __table_args__ = (UniqueConstraint("card_id", "version_number"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    card_id: Mapped[str] = mapped_column(ForeignKey("cards.id"), index=True)
    version_number: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSON)
    action: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    card: Mapped[Card] = relationship(back_populates="versions")


class GrammarRelease(Base):
    __tablename__ = 'grammar_releases'

    card_id: Mapped[str] = mapped_column(ForeignKey('cards.id', ondelete='CASCADE'), primary_key=True)
    live_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    prepared_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    auto_release: Mapped[bool] = mapped_column(Boolean, default=False)
    suspended: Mapped[bool] = mapped_column(Boolean, default=False)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class ReviewIssue(Base):
    __tablename__ = "review_issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    card_id: Mapped[str] = mapped_column(ForeignKey("cards.id"), index=True)
    issue_type: Mapped[str] = mapped_column(String(64), index=True)
    message: Mapped[str] = mapped_column(Text)
    blocking: Mapped[bool] = mapped_column(Boolean, default=True)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    card: Mapped[Card] = relationship(back_populates="issues")


class ImportConflict(Base):
    __tablename__ = "import_conflicts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    card_id: Mapped[str] = mapped_column(ForeignKey("cards.id"), index=True)
    incoming_payload: Mapped[dict] = mapped_column(JSON)
    existing_version: Mapped[int] = mapped_column(Integer)
    resolution: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_file_id: Mapped[int] = mapped_column(ForeignKey("source_files.id"), index=True)
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), index=True)
    document_type: Mapped[str] = mapped_column(String(32))
    document_title: Mapped[str] = mapped_column(String(512))
    auto_complete: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))
    book_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    textbook_id: Mapped[str | None] = mapped_column(ForeignKey("textbooks.id", ondelete="SET NULL"), nullable=True, index=True)
    coverage_levels: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    pdf_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pdf_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    declared_level: Mapped[str | None] = mapped_column(String(2), nullable=True)
    xmind_lesson_path: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    pipeline_version: Mapped[str] = mapped_column(String(32), default="1.0")
    task_key: Mapped[str] = mapped_column(String(64), index=True)
    last_safe_stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    artifact_paths: Mapped[dict] = mapped_column(JSON, default=dict)
    result_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class ConnectionCandidate(Base):
    __tablename__ = "connection_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_usage_key: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    card_id: Mapped[str] = mapped_column(ForeignKey("cards.id"), index=True)
    usage_index: Mapped[int] = mapped_column(Integer)
    card_version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), index=True)
    source_fingerprints: Mapped[dict] = mapped_column(JSON)
    source_file_id: Mapped[int | None] = mapped_column(ForeignKey("source_files.id"), nullable=True)
    import_batch_id: Mapped[int | None] = mapped_column(ForeignKey("import_batches.id"), nullable=True, index=True)
    skip_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    exercise: Mapped["ConnectionExercise | None"] = relationship(back_populates="candidate", uselist=False, cascade="all, delete-orphan")
    generation_jobs: Mapped[list["ConnectionGenerationJob"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")


class ConnectionGenerationJob(Base):
    __tablename__ = "connection_generation_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("connection_candidates.id"), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    input_fingerprint: Mapped[str] = mapped_column(String(80))
    workflow_version: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), index=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    last_safe_stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    candidate: Mapped[ConnectionCandidate] = relationship(back_populates="generation_jobs")
    raw_candidates: Mapped[list["ConnectionRawCandidate"]] = relationship(back_populates="job", cascade="all, delete-orphan")


class ConnectionRawCandidate(Base):
    __tablename__ = "connection_raw_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("connection_generation_jobs.id"), index=True)
    raw_output: Mapped[str] = mapped_column(Text)
    parsed_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    schema_version: Mapped[str] = mapped_column(String(16))
    workflow_version: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    job: Mapped[ConnectionGenerationJob] = relationship(back_populates="raw_candidates")


class ConnectionExercise(Base):
    __tablename__ = "connection_exercises"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    source_usage_key: Mapped[str] = mapped_column(ForeignKey("connection_candidates.source_usage_key"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    current_version_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_publication_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stale_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    candidate: Mapped[ConnectionCandidate] = relationship(back_populates="exercise")
    versions: Mapped[list["ConnectionExerciseVersion"]] = relationship(back_populates="exercise", cascade="all, delete-orphan", order_by="ConnectionExerciseVersion.version_number")
    publications: Mapped[list["ConnectionPublication"]] = relationship(back_populates="exercise", cascade="all, delete-orphan", order_by="ConnectionPublication.id")
    issues: Mapped[list["ConnectionReviewIssue"]] = relationship(back_populates="exercise", cascade="all, delete-orphan")


class ConnectionExerciseVersion(Base):
    __tablename__ = "connection_exercise_versions"
    __table_args__ = (UniqueConstraint("exercise_id", "version_number"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exercise_id: Mapped[str] = mapped_column(ForeignKey("connection_exercises.id"), index=True)
    version_number: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSON)
    morphology_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    validation_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    action: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    exercise: Mapped[ConnectionExercise] = relationship(back_populates="versions")


class ConnectionPublication(Base):
    __tablename__ = "connection_publications"
    __table_args__ = (UniqueConstraint("exercise_id", "version_number"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exercise_id: Mapped[str] = mapped_column(ForeignKey("connection_exercises.id"), index=True)
    version_number: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSON)
    source_fingerprints: Mapped[dict] = mapped_column(JSON)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    exercise: Mapped[ConnectionExercise] = relationship(back_populates="publications")


class ConnectionReviewIssue(Base):
    __tablename__ = "connection_review_issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exercise_id: Mapped[str] = mapped_column(ForeignKey("connection_exercises.id"), index=True)
    version_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    code: Mapped[str] = mapped_column(String(64), index=True)
    message: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(16), default="error")
    blocking: Mapped[bool] = mapped_column(Boolean, default=True)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    exercise: Mapped[ConnectionExercise] = relationship(back_populates="issues")


class AudioAsset(Base):
    __tablename__ = "audio_assets"
    __table_args__ = (
        UniqueConstraint("card_id", "slot_key", "input_fingerprint", name="uq_audio_asset_version"),
        Index("uq_audio_asset_published_slot", "card_id", "slot_key", unique=True,
              sqlite_where=text("status = 'PUBLISHED'")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    card_id: Mapped[str] = mapped_column(ForeignKey("cards.id"), index=True)
    usage_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    slot_key: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    source_text: Mapped[str] = mapped_column(Text)
    adapted_text: Mapped[str] = mapped_column(Text)
    synthesis_text_override: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    engine: Mapped[str] = mapped_column(String(64))
    engine_version: Mapped[str] = mapped_column(String(32))
    model_uuid: Mapped[str] = mapped_column(String(36))
    voice_name: Mapped[str] = mapped_column(String(128))
    style_id: Mapped[int] = mapped_column(Integer)
    preset_version: Mapped[str] = mapped_column(String(32))
    speed: Mapped[float] = mapped_column(Float)
    pitch: Mapped[float] = mapped_column(Float)
    status: Mapped[AudioAssetStatus] = mapped_column(Enum(AudioAssetStatus), index=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    wav_relative_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    mp3_relative_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class AudioJob(Base):
    __tablename__ = "audio_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scope: Mapped[str] = mapped_column(String(16))
    import_batch_id: Mapped[int | None] = mapped_column(ForeignKey("import_batches.id"), nullable=True, index=True)
    status: Mapped[AudioJobStatus] = mapped_column(Enum(AudioJobStatus), index=True)
    requested_count: Mapped[int] = mapped_column(Integer, default=0)
    completed_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=2)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AudioJobItem(Base):
    __tablename__ = "audio_job_items"
    __table_args__ = (UniqueConstraint("job_id", "asset_id", name="uq_audio_job_asset"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("audio_jobs.id"), index=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("audio_assets.id"), index=True)
    status: Mapped[AudioJobItemStatus] = mapped_column(Enum(AudioJobItemStatus), index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class LearningUser(Base):
    __tablename__ = "learning_users"
    __table_args__ = (
        CheckConstraint("status IN ('pending_verification', 'active', 'disabled', 'pending_deletion')", name="ck_learning_user_status"),
        CheckConstraint("avatar_key IS NULL OR avatar_key IN ('avatar_01', 'avatar_02', 'avatar_03', 'avatar_04', 'avatar_05', 'avatar_06')", name="ck_learning_user_avatar"),
        CheckConstraint("nickname IS NULL OR length(trim(nickname)) BETWEEN 1 AND 30", name="ck_learning_user_nickname"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    normalized_email: Mapped[str | None] = mapped_column(String(254), nullable=True, unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    nickname: Mapped[str | None] = mapped_column(String(30), nullable=True)
    avatar_key: Mapped[str | None] = mapped_column(String(16), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending_verification", server_default="pending_verification", index=True)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deletion_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"), index=True)
    session_token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    csrf_token_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AccountToken(Base):
    __tablename__ = "account_tokens"
    __table_args__ = (
        CheckConstraint("purpose IN ('verify_email', 'reset_password', 'change_email')", name="ck_account_token_purpose"),
        Index("ix_account_tokens_user_purpose", "user_id", "purpose"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"))
    purpose: Mapped[str] = mapped_column(String(32))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    target_email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class UserPreference(Base):
    __tablename__ = "user_preferences"
    __table_args__ = (
        CheckConstraint("volume BETWEEN 0 AND 100", name="ck_user_preference_volume"),
        CheckConstraint("theme IN ('system', 'light')", name="ck_user_preference_theme"),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"), primary_key=True)
    sound_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("1"))
    volume: Mapped[int] = mapped_column(Integer, default=70, server_default="70")
    show_reading: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("1"))
    autoplay_title_audio: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))
    autoplay_example_audio: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))
    theme: Mapped[str] = mapped_column(String(16), default="system", server_default="system")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class GrammarFavorite(Base):
    __tablename__ = "grammar_favorites"
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"), primary_key=True)
    card_id: Mapped[str] = mapped_column(String(17), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class UserWrongAnswer(Base):
    __tablename__ = "user_wrong_answers"
    __table_args__ = (
        UniqueConstraint("user_id", "card_id", "usage_index", name="uq_wrong_answer_meaning"),
        UniqueConstraint("user_id", "exercise_id", name="uq_wrong_answer_connection"),
        CheckConstraint("(practice_type = 'meaning' AND card_id IS NOT NULL AND usage_index IS NOT NULL AND usage_index >= 0 AND exercise_id IS NULL) OR (practice_type = 'connection' AND exercise_id IS NOT NULL AND card_id IS NULL AND usage_index IS NULL)", name="ck_wrong_answer_identity"),
        CheckConstraint("wrong_count >= 1", name="ck_wrong_answer_count"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"), index=True)
    practice_type: Mapped[str] = mapped_column(String(16))
    card_id: Mapped[str | None] = mapped_column(String(17), nullable=True)
    usage_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    exercise_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    first_attempt_correct: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))
    wrong_count: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuthRateLimit(Base):
    __tablename__ = "auth_rate_limits"
    __table_args__ = (
        UniqueConstraint("key_hash", "purpose", "window_started_at", name="uq_auth_rate_limit_window"),
        CheckConstraint("attempt_count >= 0", name="ck_auth_rate_limit_count"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key_hash: Mapped[str] = mapped_column(String(64))
    purpose: Mapped[str] = mapped_column(String(32))
    window_started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class SecurityAuditEvent(Base):
    __tablename__ = "security_audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("learning_users.id", ondelete="SET NULL"), nullable=True, index=True)
    event: Mapped[str] = mapped_column(String(64))
    result: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)


class PracticeSession(Base):
    __tablename__ = "practice_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id"), index=True)
    practice_type: Mapped[str] = mapped_column(String(16), index=True)
    level: Mapped[str] = mapped_column(String(16), index=True)
    scope_key: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    book_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    selected_levels: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="active", index=True)
    content_fingerprint: Mapped[str] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reward_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reward_result: Mapped[str | None] = mapped_column(String(32), nullable=True)

    items: Mapped[list["PracticeSessionItem"]] = relationship(back_populates="session", cascade="all, delete-orphan", order_by="PracticeSessionItem.position")


class ComprehensiveRound(Base):
    __tablename__ = "comprehensive_rounds"
    __table_args__ = (UniqueConstraint("user_id", "book_title"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id"), index=True)
    book_title: Mapped[str] = mapped_column(String(512))
    state: Mapped[dict] = mapped_column(JSON)
    version: Mapped[int] = mapped_column(Integer, default=1)


class Textbook(Base):
    __tablename__ = "textbooks"
    __table_args__ = (UniqueConstraint("owner_user_id", "upload_key", name="uq_textbook_upload_key"),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(512))
    scope_title: Mapped[str] = mapped_column(String(512), unique=True)
    owner_user_id: Mapped[str | None] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"), nullable=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    color: Mapped[str] = mapped_column(String(7), default="#687e87")
    levels: Mapped[list[str]] = mapped_column(JSON, default=list)
    upload_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    listed: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("1"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class TextbookMaterial(Base):
    __tablename__ = "textbook_materials"
    __table_args__ = (UniqueConstraint("textbook_id", "source_file_id", name="uq_textbook_material_source"),
        CheckConstraint("level IS NULL OR level IN ('N1','N2','N3','N4','N5')", name="ck_material_level"))

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    textbook_id: Mapped[str] = mapped_column(ForeignKey("textbooks.id"), index=True)
    source_file_id: Mapped[int] = mapped_column(ForeignKey("source_files.id"), index=True)
    filename: Mapped[str] = mapped_column(String(512))
    level: Mapped[str | None] = mapped_column(String(2), nullable=True)
    level_managed: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class TextbookUploadAttempt(Base):
    __tablename__ = "textbook_upload_attempts"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"), index=True)
    textbook_id: Mapped[str | None] = mapped_column(ForeignKey("textbooks.id", ondelete="SET NULL"), nullable=True)
    textbook_name: Mapped[str] = mapped_column(String(512), default="")
    files: Mapped[list[dict]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(32), index=True)
    stage: Mapped[str] = mapped_column(String(32))
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    upload_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class UserTextbookSelection(Base):
    __tablename__ = "user_textbook_selections"
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"), primary_key=True)
    textbook_id: Mapped[str] = mapped_column(ForeignKey("textbooks.id", ondelete="CASCADE"))


class UserTextbookPlan(Base):
    __tablename__ = "user_textbook_plans"
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id", ondelete="CASCADE"), primary_key=True)
    textbook_id: Mapped[str] = mapped_column(ForeignKey("textbooks.id", ondelete="CASCADE"), primary_key=True)
    daily_goal: Mapped[int] = mapped_column(Integer, default=10)


class PracticeSessionItem(Base):
    __tablename__ = "practice_session_items"
    __table_args__ = (UniqueConstraint("session_id", "question_id", name="uq_practice_session_question"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("practice_sessions.id"), index=True)
    question_id: Mapped[str] = mapped_column(String(128))
    position: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16), default="pending")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    removal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    first_wrong_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    session: Mapped[PracticeSession] = relationship(back_populates="items")


class LearningDaySummary(Base):
    __tablename__ = "learning_day_summaries"
    __table_args__ = (UniqueConstraint("user_id", "local_date", name="uq_learning_day_user_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id"), index=True)
    local_date: Mapped[date] = mapped_column(Date, index=True)
    completed_questions: Mapped[int] = mapped_column(Integer, default=0)
    qualified_by_count: Mapped[bool] = mapped_column(Boolean, default=False)
    qualified_by_reward: Mapped[bool] = mapped_column(Boolean, default=False)
    first_qualified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_learning_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class PuzzleAsset(Base):
    __tablename__ = "puzzle_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    original_filename: Mapped[str] = mapped_column(String(512))
    relative_path: Mapped[str] = mapped_column(String(1024), unique=True)
    image_format: Mapped[str] = mapped_column(String(16))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Puzzle(Base):
    __tablename__ = "puzzles"
    __table_args__ = (UniqueConstraint("year_month", name="uq_puzzle_month"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(256))
    year_month: Mapped[str] = mapped_column(String(7), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    versions: Mapped[list["PuzzleVersion"]] = relationship(back_populates="puzzle", cascade="all, delete-orphan", order_by="PuzzleVersion.version_number")


class PuzzleVersion(Base):
    __tablename__ = "puzzle_versions"
    __table_args__ = (UniqueConstraint("puzzle_id", "version_number", name="uq_puzzle_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    puzzle_id: Mapped[int] = mapped_column(ForeignKey("puzzles.id"), index=True)
    asset_id: Mapped[int | None] = mapped_column(ForeignKey("puzzle_assets.id"), nullable=True, index=True)
    version_number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16), default="draft", index=True)
    source_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    master_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    thumbnail_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    manifest_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    crop: Mapped[dict] = mapped_column(JSON, default=dict)
    generator_version: Mapped[str] = mapped_column(String(32), default="puzzle-v1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    puzzle: Mapped[Puzzle] = relationship(back_populates="versions")
    pieces: Mapped[list["PuzzlePiece"]] = relationship(back_populates="version", cascade="all, delete-orphan", order_by="PuzzlePiece.piece_id")


class PuzzlePiece(Base):
    __tablename__ = "puzzle_pieces"
    __table_args__ = (
        UniqueConstraint("puzzle_version_id", "piece_id", name="uq_puzzle_piece_id"),
        UniqueConstraint("puzzle_version_id", "row", "column", name="uq_puzzle_piece_position"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    puzzle_version_id: Mapped[int] = mapped_column(ForeignKey("puzzle_versions.id"), index=True)
    piece_id: Mapped[str] = mapped_column(String(32))
    row: Mapped[int] = mapped_column(Integer)
    column: Mapped[int] = mapped_column(Integer)
    image_path: Mapped[str] = mapped_column(String(1024))
    edges: Mapped[dict] = mapped_column(JSON)

    version: Mapped[PuzzleVersion] = relationship(back_populates="pieces")


class UserPuzzleProgress(Base):
    __tablename__ = "user_puzzle_progress"
    __table_args__ = (UniqueConstraint("user_id", "year_month", name="uq_user_puzzle_month"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id"), index=True)
    year_month: Mapped[str] = mapped_column(String(7), index=True)
    puzzle_version_id: Mapped[int] = mapped_column(ForeignKey("puzzle_versions.id"))
    acquired_count: Mapped[int] = mapped_column(Integer, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PuzzleReward(Base):
    __tablename__ = "puzzle_rewards"
    __table_args__ = (
        UniqueConstraint("user_id", "local_date", name="uq_puzzle_reward_user_date"),
        UniqueConstraint("user_id", "year_month", "piece_id", name="uq_puzzle_reward_user_piece"),
        UniqueConstraint("practice_session_id", name="uq_puzzle_reward_session"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learning_users.id"), index=True)
    local_date: Mapped[date] = mapped_column(Date, index=True)
    year_month: Mapped[str] = mapped_column(String(7), index=True)
    puzzle_version_id: Mapped[int] = mapped_column(ForeignKey("puzzle_versions.id"))
    piece_id: Mapped[str] = mapped_column(String(32))
    practice_session_id: Mapped[str | None] = mapped_column(ForeignKey("practice_sessions.id", ondelete="SET NULL", name="fk_puzzle_rewards_practice_session_id_practice_sessions"), nullable=True, index=True)
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
