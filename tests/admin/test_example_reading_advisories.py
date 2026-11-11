from types import SimpleNamespace
from sqlalchemy import select
from omedetou_admin.card_service import CardService
from omedetou_admin.models import ReviewIssue,WorkflowStatus
from omedetou_admin.grammar_workflow import grammar_item
from test_grammar_workflow import scoped_ready

EXAMPLE='reading:ambiguous_reading: 用法 1 日文例句：“上”存在多个常见读音，请人工确认'
TITLE='reading:ambiguous_reading: 语法标题：“上”存在多个常见读音，请人工确认'


def test_legacy_example_warning_is_advisory_and_does_not_block_review(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    issue=ReviewIssue(card_id=card.id,issue_type='model_warning',message=EXAMPLE,blocking=True)
    db_session.add(issue);db_session.commit();db_session.expire_all()
    assert CardService(db_session).cards.unresolved_blocking_issues(card.id)==[]
    row=grammar_item(db_session,book,card)
    assert row['stages'][0]['status']=='ready'
    assert issue.blocking is True and not issue.resolved
    CardService(db_session).publish(card.id)


def test_title_and_original_example_ocr_warnings_remain_blocking(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    for message in [TITLE,'reading:suspicious_ocr: 用法 1 日文例句：文本包含可疑 OCR 字符，请人工复核 reading','日文例句语义不完整']:
        issue=ReviewIssue(card_id=card.id,issue_type='model_warning',message=message,blocking=True)
        db_session.add(issue)
    db_session.commit()
    assert len(CardService(db_session).cards.unresolved_blocking_issues(card.id))==3


def test_new_example_warning_import_is_nonblocking_but_preserved(db_session):
    from test_import_versions import load_valid_document
    document=load_valid_document()
    document['cards']=document['cards'][:1]
    document['cards'][0]['review']['issues']=[EXAMPLE]
    document['cards'][0]['review']['status']='needs_review'
    result=CardService(db_session).import_document(document,filename='advisory.json',allow_candidate=False)
    assert result.issues==0
    from omedetou_admin.models import Card
    card=db_session.get(Card,document['cards'][0]['id'])
    assert card.workflow_status==WorkflowStatus.PENDING_REVIEW
    assert card.issues[0].message==EXAMPLE and not card.issues[0].blocking
    CardService(db_session).publish(card.id)


def test_finalization_does_not_send_example_pronunciation_warnings_to_failed_path(monkeypatch):
    import copy
    import omedetou_cards.finalize as module
    from omedetou_cards.reading import ReadingIssue
    from tests.cards.test_candidate import valid_candidate
    def enrich(card):
        card=copy.deepcopy(card);card['content']['reading']='よみ'
        for usage in card['content']['usages']:usage['example']['reading']='れいぶん' if usage['example'].get('ja') else None
        return card,[ReadingIssue('ambiguous_reading','用法 1 日文例句：“上”存在多个常见读音，请人工确认')]
    monkeypatch.setattr(module,'enrich_card_readings',enrich)
    document,stats=module.finalize_document({'title':'测试','type':'ordinary_pdf'},[valid_candidate()],'2026-11-09T12:00:00+08:00')
    assert stats['reading_review_count']==0
    assert EXAMPLE in document['cards'][0]['review']['issues']
