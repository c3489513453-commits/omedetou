from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BACKEND_DOCS = ROOT / "docs" / "backend"


def test_backend_coordination_entrypoints() -> None:
    readme_path = BACKEND_DOCS / "README.md"
    status_path = BACKEND_DOCS / "integration-status.md"

    assert readme_path.exists()
    assert status_path.exists()

    readme = readme_path.read_text(encoding="utf-8")
    for required in (
        "contracts/",
        "handoffs/",
        "branch-prompts.md",
        "后台总控",
        "卡片审核",
        "资料上传",
        "资料解析",
        "Dify 对接",
        "Reading 审核",
        "学习端接口",
    ):
        assert required in readme

    status = status_path.read_text(encoding="utf-8")
    for state in ("planned", "in_progress", "ready_for_integration", "integrated", "blocked"):
        assert state in status
    for field in ("基线", "分支", "提交", "依赖", "验证", "影响合同"):
        assert field in status
    assert "| 后台协作文档体系 | integrated |" in status


def test_backend_contracts_and_handoffs_are_complete() -> None:
    contract_names = ("card-data", "processing-job", "review-publish", "source-metadata", "learning-api")
    handoff_names = (
        "admin-control",
        "card-review",
        "source-upload",
        "source-processing",
        "dify-integration",
        "reading-review",
        "learning-api",
        "example-grammar-highlights",
    )

    headings = []
    for name in contract_names:
        path = BACKEND_DOCS / "contracts" / f"{name}.md"
        assert path.exists(), path
        content = path.read_text(encoding="utf-8")
        for heading in ("## 稳定合同", "## 兼容规则", "## 变更流程"):
            assert heading in content
        assert "当前进度" not in content

    for name in handoff_names:
        path = BACKEND_DOCS / "handoffs" / f"{name}.md"
        assert path.exists(), path
        content = path.read_text(encoding="utf-8")
        for heading in ("## 负责范围", "## 不负责", "## 当前实现", "## 验证方式", "## 未完成事项", "## 交接要求"):
            assert heading in content
        top_heading = next(line for line in content.splitlines() if line.startswith("# "))
        headings.append(top_heading)

    assert len(headings) == len(set(headings)) == len(handoff_names)


def test_branch_prompts_define_safe_work_boundaries() -> None:
    path = BACKEND_DOCS / "branch-prompts.md"
    assert path.exists()
    content = path.read_text(encoding="utf-8")

    domains = {
        "后台总控": "handoffs/admin-control.md",
        "卡片审核": "handoffs/card-review.md",
        "资料上传": "handoffs/source-upload.md",
        "资料解析": "handoffs/source-processing.md",
        "Dify 对接": "handoffs/dify-integration.md",
        "Reading 审核": "handoffs/reading-review.md",
        "学习端接口": "handoffs/learning-api.md",
    }
    for domain, handoff in domains.items():
        section = content.split(f"## {domain}分支提示词", 1)[1].split("\n## ", 1)[0]
        assert handoff in section
        assert "docs/backend/README.md" in section
        assert "不得扩大到其他工作域" in section
        assert "先检查当前分支状态" in section
        assert "更新自己的 handoff 与 integration-status" in section
        assert "运行本工作域测试" in section
        assert "不得删除或重写全项目总交接历史" in section


def test_global_handoff_links_to_backend_coordination_without_losing_history() -> None:
    path = ROOT / "docs" / "project-complete-handoff-2026-09-29.md"
    assert path.exists()
    content = path.read_text(encoding="utf-8")

    assert content.startswith("# 日语语法卡项目完整交接说明")
    for chapter in range(1, 19):
        assert f"## {chapter}." in content

    assert "## 后台分支协作入口" in content
    assert "docs/backend/README.md" in content
    assert "docs/backend/integration-status.md" in content
    assert "docs/backend/branch-prompts.md" in content
    assert "详细后台记录以后进入 `docs/backend/handoffs/`" in content


def test_admin_launch_command_loads_main_source_tree() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    admin_section = readme.split("## 本地管理后台", 1)[1].split("## 本地 MinerU", 1)[0]

    assert 'cd "D:\\02日语\\おめでどう"' in admin_section
    assert "--app-dir src" in admin_section
    assert '"D:\\02日语\\おめでどう\\.venv-admin\\Scripts\\python.exe"' in admin_section
    assert ".worktrees" not in admin_section


def test_connection_exercise_delivery_docs_are_complete() -> None:
    required = {
        "backend/contracts/connection-exercise-data.md": ("Schema 1.0", "source_usage_key", "UTF-16"),
        "backend/contracts/connection-exercise-review-publish.md": ("approve", "publish", "stale"),
        "backend/contracts/connection-exercise-learning-api.md": ("GET /api/learning/connection-exercises", "correct_option_id", "1.0"),
        "backend/handoffs/connection-exercises.md": ("## 负责范围", "## 验证方式", "## 交接要求"),
        "connection-exercise-dify-guide.md": ("connection-exercise-v1", "CONNECTION_DIFY_API_KEY", "app-"),
        "connection-exercise-migration-guide.md": ("0005", "downgrade", "upgrade"),
        "connection-exercise-admin-guide.md": ("候选库", "生成接续练习", "发布"),
        "connection-exercise-sample-validation.md": ("动词", "名词", "い形容词", "な形容词", "固定表达"),
    }
    for relative, markers in required.items():
        path = ROOT / "docs" / relative
        assert path.exists(), path
        content = path.read_text(encoding="utf-8")
        for marker in markers:
            assert marker in content, (path, marker)

    status = (BACKEND_DOCS / "integration-status.md").read_text(encoding="utf-8")
    assert "| 接续练习生产线 | ready_for_integration |" in status
    readme = (BACKEND_DOCS / "README.md").read_text(encoding="utf-8")
    assert "handoffs/connection-exercises.md" in readme
    prompts = (BACKEND_DOCS / "branch-prompts.md").read_text(encoding="utf-8")
    assert "## 接续练习生产线分支提示词" in prompts
