from __future__ import annotations
from .api.grammar_workflow import router as grammar_workflow_router

from contextlib import asynccontextmanager
from html import escape
from ipaddress import ip_address
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .api.imports import router as imports_router
from .api.auth import router as auth_router
from .api.me import router as me_router
from .api.users import router as users_router, mail_router
from .account_service import AccountService
from .account_deletion_runner import AccountDeletionRunner
from .auth_service import AuthError, AuthService
from .api.cards import router as cards_router
from .api.dashboard import router as dashboard_router
from .api.learning import router as learning_router
from .api.grammar_library import router as grammar_library_router
from .api.processing import router as processing_router
from .api.integrations import router as integrations_router
from .api.source_management import router as source_management_router
from .api.connection_exercises import router as connection_exercises_router
from .api.audio import router as audio_router
from .api.practice import router as practice_router
from .api.comprehensive import router as comprehensive_router
from .api.textbooks import router as textbooks_router
from .api.puzzles import assets_router as puzzle_assets_router, router as puzzles_router
from .config import Settings
from .connection_dify_client import ConnectionDifyClient
from .connection_job_runner import ConnectionJobRunner
from .connection_jobs import reconcile_connection_generation_jobs
from .connection_repository import sync_existing_published_connection_candidates
from .db import create_engine_for, migrate_database, session_factory
from .dify_client import DifyClient
from .job_runner import JobRunner
from .processing_pipeline import ProcessingPipeline
from .secret_store import SecretStore
from .source_adapters import OrdinaryPdfAdapter, ScannedPdfAdapter, XMindAdapter
from .audio_jobs import AudioJobRunner
from .audio_assets import sync_existing_published_audio_assets
from .audio_storage import AudioStorage, ffmpeg_transcoder
from .tts_engine import AivisSpeechEngine
from .puzzle_storage import PuzzleStorage
from .textbooks import enqueue_private_connections
from .private_audio import enqueue_private_audio


def is_loopback_host(host: str) -> bool:
    if host.casefold() == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def is_learning_route(path: str) -> bool:
    return path in {"/api/health", "/api/me"} or path.startswith(
        ("/api/auth/", "/api/me/", "/api/learning/", "/api/audio/public/"))


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or Settings.from_env()
    local_admin = is_loopback_host(active_settings.host)
    engine = create_engine_for(active_settings)
    migrate_database(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        from .textbook_workflow import recover_upload_attempts
        recover_upload_attempts(app)
        app.state.job_runner.start()
        app.state.connection_job_runner.start()
        app.state.audio_job_runner.start()
        enqueue_private_audio(app)
        app.state.account_deletion_runner.start()
        if app.state.secret_store.get_dify_key():
            app.state.job_runner.enqueue_queued()
        if app.state.secret_store.get_connection_dify_key():
            app.state.connection_job_runner.enqueue_queued()
            enqueue_private_connections(app)
        try:
            yield
        finally:
            app.state.account_deletion_runner.stop()
            app.state.audio_job_runner.stop()
            app.state.connection_job_runner.stop()
            app.state.job_runner.stop()

    app = FastAPI(title="おめでとう Grammar Card Admin", lifespan=lifespan)
    app.state.settings = active_settings
    app.state.engine = engine
    app.state.session_factory = session_factory(engine)
    app.state.auth_service = AuthService(app.state.session_factory, active_settings)
    app.state.account_service = AccountService(app.state.auth_service)
    app.state.account_deletion_runner = AccountDeletionRunner(app.state.account_service)

    @app.exception_handler(AuthError)
    async def auth_error(_request: Request, exc: AuthError):
        headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after is not None else None
        return JSONResponse({"detail": exc.detail, "code": exc.code}, status_code=exc.status_code, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        if request.url.path.startswith(("/api/auth/", "/api/me", "/api/users", "/api/dev-mail")):
            return JSONResponse({"detail": "Invalid request", "code": "validation_error"}, status_code=422)
        return await request_validation_exception_handler(request, exc)
    app.state.secret_store = SecretStore(active_settings.project_root / "data" / "admin" / "secrets.json")
    app.state.audio_storage = AudioStorage(
        active_settings.audio_root,
        lambda source, target: ffmpeg_transcoder(active_settings.ffmpeg_path, source, target),
    )
    app.state.puzzle_storage = PuzzleStorage(
        active_settings.puzzle_root,
        max_upload_bytes=active_settings.max_puzzle_upload_bytes,
        max_pixels=active_settings.max_puzzle_pixels,
    )
    with app.state.session_factory() as session:
        sync_existing_published_connection_candidates(session)
        reconcile_connection_generation_jobs(
            session,
            dify_configured=bool(app.state.secret_store.get_connection_dify_key()),
        )
        sync_existing_published_audio_assets(session)
        # Retain superseded audio history; starting the admin must not delete assets/files.
    app.state.dify_client = DifyClient(active_settings.dify_base_url, app.state.secret_store.get_dify_key)
    app.state.connection_dify_client = ConnectionDifyClient(
        active_settings.connection_dify_base_url,
        app.state.secret_store.get_connection_dify_key,
    )
    app.state.connection_job_runner = ConnectionJobRunner(app.state.session_factory, app.state.connection_dify_client)
    pipeline = ProcessingPipeline(
        app.state.session_factory,
        active_settings.generated_root,
        app.state.dify_client,
        {
            "ordinary_pdf": OrdinaryPdfAdapter(active_settings.project_root, runtime_root=active_settings.mineru_root),
            "scanned_pdf": ScannedPdfAdapter(active_settings.project_root, runtime_root=active_settings.mineru_root),
            "xmind": XMindAdapter(),
        },
        upload_root=active_settings.upload_root,
        private_publication_handler=lambda textbook_id: (enqueue_private_connections(app, textbook_id), enqueue_private_audio(app, textbook_id)),
    )
    app.state.job_runner = JobRunner(app.state.session_factory, pipeline)
    app.state.tts_engine = AivisSpeechEngine(active_settings.tts_engine_url)
    app.state.audio_job_runner = AudioJobRunner(app.state.session_factory, app.state.tts_engine, app.state.audio_storage)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    routers = [imports_router, auth_router, me_router, cards_router, dashboard_router,
               learning_router, grammar_library_router, processing_router, integrations_router, source_management_router, grammar_workflow_router,
               connection_exercises_router, audio_router, practice_router, puzzles_router,
               puzzle_assets_router, users_router, textbooks_router]
    if local_admin and active_settings.mail_backend == "filesystem":
        routers.append(mail_router)
    for router in routers:
        # Use only the configured binding, never proxy/request headers. This
        # central allowlist also covers learning and admin paths in one router.
        if not local_admin:
            router = APIRouter(routes=[route for route in router.routes if is_learning_route(route.path)])
        app.include_router(router)
    app.include_router(comprehensive_router)
    if local_admin:
        static_root = Path(__file__).with_name("static")
        app.mount("/static", StaticFiles(directory=static_root), name="static")

        @app.get("/", include_in_schema=False)
        def admin_page():
            shell = (static_root / "index.html").read_text(encoding="utf-8")
            shell = shell.replace('data-public-origin=""',
                                  f'data-public-origin="{escape(active_settings.public_origin, quote=True)}"', 1)
            return HTMLResponse(shell, headers={"Cache-Control": "no-store"})

    return app
