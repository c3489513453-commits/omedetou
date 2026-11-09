from omedetou_admin.job_runner import JobRunner
from omedetou_admin.models import JobStatus, ProcessingJob, SourceFile


def test_startup_recovery_marks_interrupted_jobs_retryable(db_session):
    source = SourceFile(filename="x.pdf", stored_path="x.pdf", sha256="c" * 64, media_type="application/pdf", size_bytes=1)
    db_session.add(source); db_session.flush()
    for status in (JobStatus.PARSING, JobStatus.GENERATING, JobStatus.VALIDATING):
        db_session.add(ProcessingJob(source_file_id=source.id, status=status, document_type="ordinary_pdf", document_title="x", pipeline_version="1", task_key=status.value, artifact_paths={}, result_summary={}, last_safe_stage="parsed" if status != JobStatus.PARSING else None))
    db_session.commit()
    JobRunner(lambda: db_session, pipeline=None).recover_interrupted()
    db_session.expire_all()
    jobs = db_session.query(ProcessingJob).all()
    assert all(job.status == JobStatus.FAILED for job in jobs)
    assert all("中断" in job.error_summary for job in jobs)
