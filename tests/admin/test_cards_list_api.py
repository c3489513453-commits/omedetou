import copy

from fastapi.testclient import TestClient

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card, WorkflowStatus
from tests.admin.test_audio_assets import add_published_card


def test_card_list_filters_by_level_and_returns_status_counts(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        with app.state.session_factory() as session:
            n2 = add_published_card(session)
            n2_draft = copy.deepcopy(n2.draft_payload)
            n2_draft["source"]["level"] = "N2"
            n2.draft_payload = n2_draft
            n2.published_payload = copy.deepcopy(n2_draft)
            n1_payload = {**n2.draft_payload, "id": "card_level_n1", "source": {**n2.draft_payload["source"], "level": "N1"}}
            session.add(Card(
                id="card_level_n1", workflow_status=WorkflowStatus.ARCHIVED,
                original_payload=n1_payload, draft_payload=n1_payload, published_payload=None,
            ))
            session.commit()

        response = client.get("/api/cards", params={"level": "N2", "page_size": 100})

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [n2.id]
    assert response.json()["items"][0]["level"] == "N2"
    assert response.json()["status_counts"]["published"] == 1
    assert response.json()["status_counts"]["archived"] == 0
