from fastapi.testclient import TestClient
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings


class MemorySecrets:
    value = None
    connection_value = None
    def get_dify_key(self): return self.value
    def put_dify_key(self, value): self.value = value
    def get_connection_dify_key(self): return self.connection_value
    def put_connection_dify_key(self, value): self.connection_value = value


class FakeDify:
    def ping(self): return True


def test_dify_integration_api_never_returns_complete_key(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    app.state.secret_store = MemorySecrets()
    app.state.dify_client = FakeDify()
    with TestClient(app) as client:
        saved = client.put("/api/integrations/dify", json={"api_key": "app-very-secret-value"})
        assert saved.status_code == 200
        assert saved.json() == {"configured": True, "reachable": True, "masked_suffix": "alue"}
        fetched = client.get("/api/integrations/dify")
        assert "app-very-secret-value" not in fetched.text


def test_dify_integration_rejects_model_provider_key(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    app.state.secret_store = MemorySecrets()
    app.state.dify_client = FakeDify()
    with TestClient(app) as client:
        response = client.put("/api/integrations/dify", json={"api_key": "sk-model-provider-key"})
    assert response.status_code == 422
    assert "app-" in response.json()["detail"]
    assert "sk-" in response.json()["detail"]


def test_connection_dify_integration_uses_independent_masked_key(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    app.state.secret_store = MemorySecrets()
    app.state.connection_dify_client = FakeDify()
    with TestClient(app) as client:
        saved = client.put("/api/integrations/connection-dify", json={"api_key": "app-connection-secret"})
        assert saved.status_code == 200
        assert saved.json() == {"configured": True, "reachable": True, "masked_suffix": "cret"}
        fetched = client.get("/api/integrations/connection-dify")
        assert "app-connection-secret" not in fetched.text
