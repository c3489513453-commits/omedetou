from fastapi.testclient import TestClient
from learning_auth import authenticate
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from test_textbook_api import pdf_bytes


def test_upload_audit_records_validation_failure_and_accepted_sources(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client, 'audit-owner')
        failed = client.post('/api/learning/textbooks', data={'name':'损坏资料'}, files=[('files',('bad.pdf',b'broken','application/pdf'))])
        assert failed.status_code == 422
        accepted = client.post('/api/learning/textbooks', data={'name':'个人教材'}, files=[('files',('one.pdf',pdf_bytes(),'application/pdf'))])
        assert accepted.status_code == 200
        rows = client.get('/api/textbook-uploads').json()['items']
        assert len(rows) == 2
        failure = next(row for row in rows if row['status'] == 'failed')
        success = next(row for row in rows if row['status'] == 'accepted')
        assert failure['textbook_id'] is None and failure['stage'] == 'validation'
        assert failure['files'][0] == {'filename':'bad.pdf','size_bytes':6}
        assert failure['error_summary'] and failure['owner_user_id'] == success['owner_user_id']
        assert success['textbook_id'] == accepted.json()['item']['id']
        assert client.get('/api/textbook-uploads?status=failed').json()['total'] == 1
        assert client.get('/api/textbook-uploads?owner_user_id=other').json()['items'] == []


def test_client_report_is_owner_bound_and_cannot_claim_files_received(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client, 'report-owner')
        response = client.post('/api/learning/textbooks/upload-failures', json={
            'textbook_name':'网络失败', 'files':[{'filename':'secret.pdf','size_bytes':17}],
            'upload_key':'same-upload', 'owner_user_id':'other', 'error_summary':'untrusted'})
        assert response.status_code == 200
        row = client.get('/api/textbook-uploads').json()['items'][0]
        assert row['owner_user_id'] != 'other'
        assert row['status'] == 'client_reported_failure' and row['stage'] == 'client_network'
        assert row['textbook_id'] is None and row['error_summary'] != 'untrusted'
        oversized = client.post('/api/learning/textbooks/upload-failures', json={'textbook_name':'x'*513, 'files':[]})
        assert oversized.status_code == 422
