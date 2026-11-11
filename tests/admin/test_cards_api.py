import copy
import json
from pathlib import Path

from fastapi.testclient import TestClient
from learning_auth import authenticate

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card, WorkflowStatus
from omedetou_cards.ids import build_card_id


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"


def import_card(client: TestClient) -> dict:
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    response = client.post(
        "/api/imports/json",
        files={"file": ("lesson.json", json.dumps(document).encode(), "application/json")},
        data={"allow_candidate": "false"},
    )
    assert response.status_code == 200
    return document["cards"][0]


def split_cards_payload(detail: dict, *, second_grammar: str | None = None) -> dict:
    content = detail["draft_payload"]["content"]
    cards = []
    for index, usage in enumerate(content["usages"]):
        cards.append({
            "usage_index": index,
            "grammar": second_grammar if index == 1 and second_grammar else content["grammar"],
            "reading": "～えない" if index == 1 and second_grammar else content["reading"],
            "variants": [] if index == 1 and second_grammar else content["variants"],
            "usage": usage,
        })
    return {"expected_version": detail["version_number"], "cards": cards}


def test_split_draft_keeps_matching_usage_headers_in_one_card(runtime_root) -> None:
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        original = import_card(client)
        detail = client.get(f"/api/cards/{original['id']}").json()

        saved = client.put(
            f"/api/cards/{original['id']}/split-draft",
            json=split_cards_payload(detail),
        )

        assert saved.status_code == 200
        assert saved.json()["created_card_ids"] == []
        assert saved.json()["split_count"] == 1
        assert len(saved.json()["card"]["draft_payload"]["content"]["usages"]) == 2
        assert client.get("/api/cards").json()["total"] == 1


def test_split_draft_creates_independent_card_when_second_header_changes(runtime_root) -> None:
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        original = import_card(client)
        detail = client.get(f"/api/cards/{original['id']}").json()
        source = detail["draft_payload"]["source"]
        new_id = build_card_id(source, "～得ない", [])

        saved = client.put(
            f"/api/cards/{original['id']}/split-draft",
            json=split_cards_payload(detail, second_grammar="～得ない"),
        )

        assert saved.status_code == 200
        assert saved.json()["created_card_ids"] == [new_id]
        assert saved.json()["split_count"] == 2
        first = client.get(f"/api/cards/{original['id']}").json()
        second = client.get(f"/api/cards/{new_id}").json()
        assert first["draft_payload"]["content"]["grammar"] == "～甲斐があって"
        assert len(first["draft_payload"]["content"]["usages"]) == 1
        assert second["draft_payload"]["content"]["grammar"] == "～得ない"
        assert second["draft_payload"]["content"]["reading"] == "～えない"
        assert second["draft_payload"]["content"]["variants"] == []
        assert len(second["draft_payload"]["content"]["usages"]) == 1
        assert second["workflow_status"] == "edited_pending_confirmation"


def test_split_draft_conflicts_are_atomic(runtime_root) -> None:
    settings = Settings.from_env(project_root=runtime_root)
    app = create_app(settings)
    with TestClient(app) as client:
        original = import_card(client)
        detail = client.get(f"/api/cards/{original['id']}").json()
        source = detail["draft_payload"]["source"]
        new_id = build_card_id(source, "～得ない", [])
        with app.state.session_factory() as session:
            payload = copy.deepcopy(detail["draft_payload"])
            payload["id"] = new_id
            payload["content"]["grammar"] = "既存卡"
            session.add(Card(
                id=new_id,
                workflow_status=WorkflowStatus.PENDING_REVIEW,
                original_payload=payload,
                draft_payload=payload,
                version_number=1,
            ))
            session.commit()

        conflict = client.put(
            f"/api/cards/{original['id']}/split-draft",
            json=split_cards_payload(detail, second_grammar="～得ない"),
        )
        stale = client.put(
            f"/api/cards/{original['id']}/split-draft",
            json={**split_cards_payload(detail), "expected_version": 0},
        )
        invalid = split_cards_payload(detail)
        invalid["cards"][1]["usage_index"] = 0
        bad_indexes = client.put(f"/api/cards/{original['id']}/split-draft", json=invalid)

        assert conflict.status_code == 409
        assert stale.status_code == 409
        assert bad_indexes.status_code == 422
        unchanged = client.get(f"/api/cards/{original['id']}").json()
        assert unchanged["version_number"] == detail["version_number"]
        assert len(unchanged["draft_payload"]["content"]["usages"]) == 2


def test_split_draft_rejects_malformed_usage_without_changing_card(runtime_root) -> None:
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        original = import_card(client)
        detail = client.get(f"/api/cards/{original['id']}").json()
        malformed = split_cards_payload(detail)
        malformed["cards"][0]["usage"]["example"] = "not-an-object"

        response = client.put(f"/api/cards/{original['id']}/split-draft", json=malformed)

        assert response.status_code == 422
        unchanged = client.get(f"/api/cards/{original['id']}").json()
        assert unchanged["version_number"] == detail["version_number"]


def test_card_list_dashboard_draft_publish_and_learning_boundary(runtime_root) -> None:
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        authenticate(client)
        original = import_card(client)
        listing = client.get("/api/cards", params={"document_type": "ordinary_pdf", "q": "甲斐"})
        dashboard = client.get("/api/dashboard")

        assert listing.status_code == 200
        assert listing.json()["total"] == 1
        assert listing.json()["items"][0]["workflow_status"] == "pending_review"
        assert dashboard.json()["statuses"]["pending_review"] == 1
        assert client.get("/api/learning/cards").json()["cards"] == []

        detail = client.get(f"/api/cards/{original['id']}").json()
        draft = copy.deepcopy(detail["draft_payload"])
        draft["content"]["grammar"] = "人工确认：～にしても"
        saved = client.put(
            f"/api/cards/{original['id']}/draft",
            json={"payload": draft, "expected_version": detail["version_number"]},
        )
        assert saved.status_code == 200
        assert saved.json()["workflow_status"] == "edited_pending_confirmation"

        stale = client.put(
            f"/api/cards/{original['id']}/draft",
            json={"payload": draft, "expected_version": detail["version_number"]},
        )
        assert stale.status_code == 409

        published = client.post(f"/api/cards/{original['id']}/publish")
        learner = client.get("/api/learning/cards")
        assert published.status_code == 200
        assert learner.json()["schema_version"] == "1.2"
        assert learner.json()["cards"] == []
        assert published.json()['workflow_status']=='archived'
        assert published.json()['release']['managed']
        assert published.json()['draft_payload']['content']['reading']=='～かいがあって'

        edited = copy.deepcopy(published.json()["draft_payload"])
        edited["content"]["grammar"] = "尚未再次发布"
        client.put(
            f"/api/cards/{original['id']}/draft",
            json={"payload": edited, "expected_version": published.json()["version_number"]},
        )
        assert client.get("/api/learning/cards").json()["cards"] == []
        with client.app.state.session_factory() as db:
            assert db.get(Card,original['id']).published_payload['content']['grammar']=='人工确认：～にしても'


def test_archive_removes_card_from_learning_and_restore_keeps_history(runtime_root) -> None:
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        authenticate(client)
        card = import_card(client)
        client.post(f"/api/cards/{card['id']}/publish")
        archived = client.post(f"/api/cards/{card['id']}/archive")
        assert archived.json()["workflow_status"] == "archived"
        assert client.get("/api/learning/cards").json()["cards"] == []
        restored = client.post(f"/api/cards/{card['id']}/restore")
        assert restored.json()["workflow_status"] == "published"
        versions = client.get(f"/api/cards/{card['id']}/versions").json()
        assert [item["action"] for item in versions][-3:] == ["publish", "archive", "restore"]


def test_list_exposes_source_and_issue_summary_and_supports_source_status_pagination(runtime_root) -> None:
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        card = import_card(client)
        page = client.get("/api/cards", params={"document_type": "ordinary_pdf", "workflow_status": "pending_review", "page": 1, "page_size": 1})
        wrong_source = client.get("/api/cards", params={"document_type": "xmind"})

        assert page.status_code == 200
        assert page.json()["total"] == 1
        assert page.json()["pages"] == 1
        assert page.json()["items"][0]["source_display"] == "第三册12课重点语法"
        assert page.json()["items"][0]["document_type"] == "ordinary_pdf"
        assert page.json()["items"][0]["issues"] == []
        assert wrong_source.json()["total"] == 0


def test_review_complete_resolves_issues_and_moves_card_to_release_shelf(runtime_root) -> None:
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    document["cards"][0]["review"] = {"status": "needs_review", "issues": ["OCR 字符待确认"], "extraction_method": "mineru_text"}
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        authenticate(client)
        client.post("/api/imports/json", files={"file": ("candidate.json", json.dumps(document).encode(), "application/json")}, data={"allow_candidate": "true"})
        card_id = document["cards"][0]["id"]
        completed = client.post(f"/api/cards/{card_id}/review-complete")
        shelf = client.get("/api/cards", params={"workflow_status": "archived"})

        assert completed.status_code == 200
        assert completed.json()["workflow_status"] == "archived"
        assert shelf.json()["total"] == 1
        assert shelf.json()["items"][0]["issues"] == []
        assert client.get("/api/learning/cards").json()["cards"] == []


def test_valid_problem_card_can_publish_directly_and_resolve_review_issues(runtime_root) -> None:
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    document["cards"][0]["review"] = {"status": "needs_review", "issues": ["人工核对后可确认"], "extraction_method": "mineru_text"}
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        authenticate(client)
        client.post("/api/imports/json", files={"file": ("candidate.json", json.dumps(document).encode(), "application/json")}, data={"allow_candidate": "true"})
        card_id = document["cards"][0]["id"]
        detail = client.get(f"/api/cards/{card_id}").json()
        payload = detail["draft_payload"]
        payload["content"]["usages"][0]["notes"] = "已人工核对"
        saved = client.put(f"/api/cards/{card_id}/draft", json={"payload": payload, "expected_version": detail["version_number"]})

        published = client.post(f"/api/cards/{card_id}/publish")
        learning = client.get("/api/learning/cards")

        assert saved.status_code == 200
        assert published.status_code == 200
        assert published.json()["workflow_status"] == "archived"
        assert published.json()["issues"] == []
        assert learning.json()["cards"] == []
        assert published.json()['release']['managed']


def test_review_complete_reports_missing_reading_as_conflict(runtime_root) -> None:
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    document["cards"][0]["content"].pop("reading")
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        imported = client.post(
            "/api/imports/json",
            files={"file": ("legacy-candidate.json", json.dumps(document).encode(), "application/json")},
            data={"allow_candidate": "true"},
        )
        card_id = document["cards"][0]["id"]
        completed = client.post(f"/api/cards/{card_id}/review-complete")

        assert imported.status_code == 200
        assert completed.status_code == 409
        assert "reading" in completed.json()["detail"]


def test_learning_api_omits_legacy_published_payloads_without_readings(runtime_root) -> None:
    settings = Settings.from_env(project_root=runtime_root)
    app = create_app(settings)
    legacy = json.loads(
        (Path(__file__).parents[1] / "cards" / "fixtures" / "valid-multi-usage.json").read_text(encoding="utf-8")
    )["cards"][0]
    with TestClient(app) as client:
        authenticate(client)
        with app.state.session_factory() as session:
            session.add(Card(
                id=legacy["id"],
                workflow_status=WorkflowStatus.PUBLISHED,
                original_payload=legacy,
                draft_payload=legacy,
                published_payload=legacy,
                version_number=1,
            ))
            session.commit()

        response = client.get("/api/learning/cards")

        assert response.status_code == 200
        assert response.json()["schema_version"] == "1.2"
        assert response.json()["cards"] == []


def test_notes_are_saved_and_neighbor_navigation_respects_filtered_order(runtime_root) -> None:
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    second = copy.deepcopy(document["cards"][0])
    second["id"] = "card_b82f06c01931"
    second["content"]["grammar"] = "～另一个语法"
    document["cards"].append(second)
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        client.post("/api/imports/json", files={"file": ("two.json", json.dumps(document).encode(), "application/json")}, data={"allow_candidate": "false"})
        card_id = document["cards"][0]["id"]
        detail = client.get(f"/api/cards/{card_id}").json()
        draft = detail["draft_payload"]
        draft["content"]["usages"][0]["notes"] = "这个注意事项需要在前端显示。"
        saved = client.put(f"/api/cards/{card_id}/draft", json={"payload": draft, "expected_version": detail["version_number"]})
        neighbors = client.get(f"/api/cards/{card_id}/neighbors", params={"document_type": "ordinary_pdf"})

        assert saved.status_code == 200
        assert saved.json()["draft_payload"]["content"]["usages"][0]["notes"] == "这个注意事项需要在前端显示。"
        assert neighbors.status_code == 200
        assert {neighbors.json()["previous"], neighbors.json()["next"]} == {None, "card_b82f06c01931"}


def test_status_counts_partition_all_cards_after_filters(runtime_root):
    import copy
    from omedetou_admin.models import Card,WorkflowStatus
    app=create_app(Settings.from_env(project_root=runtime_root))
    payload=json.loads(FIXTURE.read_text(encoding='utf-8'))['cards'][0]
    with app.state.session_factory.begin() as db:
        for index,status in enumerate(WorkflowStatus):
            card_payload=copy.deepcopy(payload);card_payload['id']=f'card_{index:012x}'
            db.add(Card(id=card_payload['id'],workflow_status=status,original_payload=card_payload,draft_payload=card_payload,published_payload=card_payload if status==WorkflowStatus.PUBLISHED else None))
    with TestClient(app) as client:
        result=client.get('/api/cards').json()
        assert result['status_counts']['all']==len(WorkflowStatus)
        assert sum(value for key,value in result['status_counts'].items() if key!='all')==result['status_counts']['all']
        for status in WorkflowStatus:
            assert client.get('/api/cards',params={'workflow_status':status.value}).json()['total']==result['status_counts'][status.value]
