"""Effective review policy also applies to existing stored warning records."""
from omedetou_cards.reading import example_reading_advisory
from .models import WorkflowStatus


def advisory_issue(issue):
    return issue.issue_type=='example_reading_missing' or (issue.issue_type=='model_warning' and example_reading_advisory(issue.message))


def blocking_issue(issue):
    return not issue.resolved and issue.blocking and not advisory_issue(issue)


def effective_card_status(card):
    unresolved=[issue for issue in card.issues if not issue.resolved]
    if card.workflow_status==WorkflowStatus.HAS_ISSUES and unresolved and all(advisory_issue(issue) for issue in unresolved):
        return WorkflowStatus.PENDING_REVIEW
    return card.workflow_status
