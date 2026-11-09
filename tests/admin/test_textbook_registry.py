import copy
import pytest
from sqlalchemy import select
from omedetou_admin.models import Card, ComprehensiveRound, LearningUser, Textbook, WorkflowStatus, UserTextbookPlan
from omedetou_admin.schemas import ProcessingJobCreate


def test_private_same_title_scope_and_legacy_progress(db_session):
    from omedetou_admin.textbooks import sync_legacy_textbooks, visible_card, textbook_item
    db = db_session
    for user in ("a", "b"):
        db.add(LearningUser(id=user, status="active"))
    db.flush()
    a = Textbook(id="a-book", title="同名", scope_title="private:a", owner_user_id="a", levels=["N3"])
    b = Textbook(id="b-book", title="同名", scope_title="private:b", owner_user_id="b", levels=["N3"])
    db.add_all([a,b]); db.flush()
    payload = {"source": {"book_title": "private:a", "level": "N3"}, "content": {"usages": [{"meaning": "测试"}]}}
    card = Card(id="c1", workflow_status=WorkflowStatus.PUBLISHED, original_payload=payload, draft_payload=payload, published_payload=payload)
    db.add(card)
    legacy = copy.deepcopy(payload); legacy["source"]["book_title"] = "蓝宝书"
    db.add(Card(id="c2", workflow_status=WorkflowStatus.PUBLISHED, original_payload=legacy, draft_payload=legacy, published_payload=legacy))
    db.add(ComprehensiveRound(user_id="a", book_title="蓝宝书", state={"number": 3, "units": ["c2::0"], "passed": ["c2::0:meaning", "c2::0:connection"], "queue": [], "card": None}, version=4))
    db.flush()
    sync_legacy_textbooks(db)
    assert visible_card(db, card, "a")
    assert not visible_card(db, card, "b")
    assert not visible_card(db, card, None)
    assert len(list(db.scalars(select(Textbook)))) == 3
    public = db.scalar(select(Textbook).where(Textbook.scope_title == "蓝宝书"))
    item = textbook_item(db, public, "a", configured=True)
    assert item["round"] == 3 and item["completed"] == 1
    assert item["scope_title"] == "蓝宝书"
    db.add(UserTextbookPlan(user_id="a", textbook_id=a.id, daily_goal=23)); db.flush()
    assert textbook_item(db, a, "a", configured=True)["daily_goal"] == 23
    assert textbook_item(db, a, "b", configured=True)["daily_goal"] == 1


def test_coverage_validation():
    job = ProcessingJobCreate(source_file_id=1, document_title="书", document_type="ordinary_pdf", coverage_levels=["N3", "N2", "N3"])
    assert job.coverage_levels == ["N3", "N2"]
    with pytest.raises(ValueError):
        ProcessingJobCreate(source_file_id=1, document_title="书", document_type="ordinary_pdf", coverage_levels=["N9"])


def test_admin_summary_includes_unpublished_problem_cards_and_excludes_archived_and_other_books(db_session):
    from omedetou_admin.models import ReviewIssue
    from omedetou_admin.textbooks import textbook_item
    db=db_session
    book=Textbook(id='summary',title='汇总教材',scope_title='汇总教材');db.add(book)
    for ident,status,scope in [('published',WorkflowStatus.PUBLISHED,'汇总教材'),('problem',WorkflowStatus.HAS_ISSUES,'汇总教材'),('review',WorkflowStatus.PENDING_REVIEW,'汇总教材'),('failed',WorkflowStatus.PROCESSING_FAILED,'汇总教材'),('archived',WorkflowStatus.ARCHIVED,'汇总教材'),('other',WorkflowStatus.HAS_ISSUES,'另一教材')]:
        payload={'source':{'book_title':scope},'content':{'grammar':'测试语法','usages':[]}}
        db.add(Card(id=ident,workflow_status=status,original_payload=payload,draft_payload=payload,published_payload=payload if ident=='published' else None))
    db.flush()
    for ident,resolved in [('problem',False),('problem',False),('review',True),('archived',False),('other',False)]:
        db.add(ReviewIssue(card_id=ident,issue_type='test',message='测试',resolved=resolved))
    db.flush()
    result=textbook_item(db,book,admin=True)
    summary=result['management_summary']
    assert summary['card_total']==4
    assert summary['published_cards']==1
    assert summary['problem_cards']==2
    assert summary['review_cards']==1
    assert summary['connection_total']==0
    assert 'management_summary' not in textbook_item(db,book)


def test_admin_connection_summary_counts_current_exercises_not_obsolete_versions(db_session):
    from omedetou_admin.models import CardVersion,ConnectionCandidate,ConnectionExercise
    from omedetou_admin.textbooks import textbook_item
    db=db_session
    book=Textbook(id='connections',title='接续统计',scope_title='接续统计');db.add(book)
    payload={'source':{'book_title':book.scope_title},'content':{'grammar':'测试','usages':[{'meaning':'测试'}]}}
    card=Card(id='card-connect',workflow_status=WorkflowStatus.PUBLISHED,original_payload=payload,draft_payload=payload,published_payload=payload)
    card.versions.append(CardVersion(version_number=2,action='publish',payload=payload));db.add(card);db.flush()
    for key,version in [('current',2),('old',1)]:
        candidate=ConnectionCandidate(source_usage_key=key,card_id=card.id,usage_index=0,card_version=version,status='eligible',source_fingerprints={})
        db.add(candidate);db.flush()
        db.add(ConnectionExercise(id=key,source_usage_key=key,status='needs_review',current_version_number=1))
    db.flush()
    summary=textbook_item(db,book,admin=True)['management_summary']
    assert summary['connection_total']==1 and summary['published_connections']==0
    assert summary['missing_connections']==1


def test_admin_summary_excludes_removed_private_material_cards(db_session):
    from omedetou_admin.models import SourceFile,TextbookMaterial,ReviewIssue,utc_now
    from omedetou_admin.textbooks import textbook_item
    db=db_session;db.add(LearningUser(id='summary-owner',status='active'));db.flush()
    book=Textbook(id='removed-book',title='同名教材',scope_title='private:removed',owner_user_id='summary-owner');db.add(book)
    source=SourceFile(filename='removed.pdf',stored_path='removed.pdf',sha256='7'*64,media_type='application/pdf',size_bytes=10);db.add(source);db.flush()
    db.add(TextbookMaterial(id='withdrawn',textbook_id=book.id,source_file_id=source.id,filename=source.filename,removed_at=utc_now()))
    payload={'source':{'book_title':book.scope_title},'content':{'grammar':'已移除','usages':[]}}
    db.add(Card(id='removed-card',workflow_status=WorkflowStatus.HAS_ISSUES,source_file_id=source.id,original_payload=payload,draft_payload=payload));db.flush()
    db.add(ReviewIssue(card_id='removed-card',issue_type='test',message='不能再统计的问题'));db.flush()
    info=textbook_item(db,book,admin=True)['management_summary']
    assert info['card_total']==0 and info['problem_cards']==0
