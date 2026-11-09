from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/integrations", tags=["integrations"])

class DifySecretInput(BaseModel): api_key: str = Field(min_length=1, max_length=1024)

def _view(request: Request) -> dict:
    key = request.app.state.secret_store.get_dify_key()
    return {"configured": bool(key), "reachable": request.app.state.dify_client.ping() if key else False, "masked_suffix": key[-4:] if key else None}

@router.get("/dify")
def get_dify(request: Request): return _view(request)

@router.put("/dify")
def put_dify(payload: DifySecretInput, request: Request):
    try:
        if not payload.api_key.strip().startswith("app-"):
            raise ValueError("这里需要 Dify 工作流 API 密钥（app- 开头），不是模型供应商密钥（sk- 开头）")
        request.app.state.secret_store.put_dify_key(payload.api_key)
        view = _view(request)
        if view["reachable"]:
            request.app.state.job_runner.enqueue_queued()
        return view
    except (ValueError, RuntimeError, OSError) as exc: raise HTTPException(422, str(exc)) from exc


def _connection_view(request: Request) -> dict:
    key = request.app.state.secret_store.get_connection_dify_key()
    return {
        "configured": bool(key),
        "reachable": request.app.state.connection_dify_client.ping() if key else False,
        "masked_suffix": key[-4:] if key else None,
    }


@router.get("/connection-dify")
def get_connection_dify(request: Request):
    return _connection_view(request)


@router.put("/connection-dify")
def put_connection_dify(payload: DifySecretInput, request: Request):
    try:
        if not payload.api_key.strip().startswith("app-"):
            raise ValueError("这里需要接续练习 Dify 工作流 API 密钥（app- 开头）")
        request.app.state.secret_store.put_connection_dify_key(payload.api_key)
        view = _connection_view(request)
        request.app.state.connection_job_runner.enqueue_queued()
        from ..textbooks import enqueue_private_connections
        enqueue_private_connections(request.app)
        return view
    except (ValueError, RuntimeError, OSError) as exc:
        raise HTTPException(422, str(exc)) from exc
