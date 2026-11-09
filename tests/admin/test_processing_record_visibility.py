from datetime import datetime, timezone

from sqlalchemy import select

from omedetou_admin.models import (
    ImportBatch, JobStatus, LearningUser, ProcessingJob, SourceFile, Textbook, TextbookMaterial,
)
from omedetou_admin.processing_records import processing_records


def test_deleted_imports_are_hidden_before_pagination_without_losing_material_history(db_session):
    db = db_session
    deleted_at = datetime.now(timezone.utc)
    db.add(LearningUser(id='owner', status='active'))
    db.flush()
    source = SourceFile(filename='source.pdf', stored_path='source.pdf', sha256='1' * 64,
                        media_type='application/pdf', size_bytes=12)
    db.add(source)
    db.flush()

    def job(title, *, status=JobStatus.COMPLETED, material=None):
        book = None
        if material:
            book = Textbook(id=title, title=title, scope_title='private:' + title, owner_user_id='owner')
            db.add(book)
            db.flush()
            db.add(TextbookMaterial(id=title, textbook_id=book.id, source_file_id=source.id,
                                   filename=title + '.pdf', removed_at=deleted_at if material == 'removed' else None))
        item = ProcessingJob(source_file_id=source.id, textbook_id=book.id if book else None,
                             book_title=book.scope_title if book else 'local', document_title=title,
                             document_type='ordinary_pdf', status=status, task_key=title)
        db.add(item)
        db.flush()
        return item

    def batch(title, *, task=None, deleted=False, kind='processing'):
        item = ImportBatch(filename=title, kind=kind, processing_job_id=task.id if task else None,
                           deleted_at=deleted_at if deleted else None)
        db.add(item)
        db.flush()
        return item

    hidden = job('deleted-local')
    hidden_batch = batch('deleted-local-batch', task=hidden, deleted=True)
    hidden_private = job('deleted-private', material='active')
    batch('deleted-private-batch', task=hidden_private, deleted=True)
    mixed = job('mixed')
    batch('deleted-child', task=mixed, deleted=True)
    active_batch = batch('active-child', task=mixed)
    removed = job('removed', status=JobStatus.FAILED, material='removed')
    batch('removed-deleted-child', task=removed, deleted=True)
    unimported = job('never-imported', status=JobStatus.COMPLETED)
    failed = job('failed', status=JobStatus.FAILED)
    queued = job('queued', status=JobStatus.QUEUED)
    batch('deleted.json', deleted=True, kind='json')
    batch('deleted-history', deleted=True, kind='historical')
    direct = batch('active.json', kind='json')
    db.commit()

    expected = {'job:' + str(item.id) for item in (mixed, removed, unimported, failed, queued)} | {'batch:' + str(direct.id)}
    pages = [processing_records(db, page=page, page_size=2) for page in range(1, 4)]
    assert all(data['total'] == 6 and data['pages'] == 3 and len(data['items']) == 2 for data in pages)
    rows = {row['id']: row for data in pages for row in data['items']}
    assert set(rows) == expected
    assert [item['id'] for item in rows['job:' + str(mixed.id)]['batches']] == [active_batch.id]
    removed_row = rows['job:' + str(removed.id)]
    assert removed_row['status'] == 'removed' and removed_row['batches'] == []
    assert not removed_row['can_retry'] and not removed_row['can_resume']
    assert processing_records(db, q='deleted')['total'] == 0
    assert processing_records(db, status='deleted')['total'] == 0
    assert processing_records(db, status='failed')['total'] == 1
    assert len(list(db.scalars(select(ImportBatch)))) == 8
    assert db.get(ImportBatch, hidden_batch.id).deleted_at is not None
    assert db.get(ProcessingJob, hidden.id) is not None
