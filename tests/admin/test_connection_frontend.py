from pathlib import Path


STATIC = Path(__file__).parents[2] / "src" / "omedetou_admin" / "static"


def test_connection_review_supports_editing_navigation_and_two_destinations():
    source = (STATIC / "app.js").read_text(encoding="utf-8")

    assert 'name="connection-option-' in source
    assert "data-save-connection" in source
    assert "data-approve-connection" in source
    assert "data-approve-publish-connection" in source
    assert "[data-publish-connection]')?.addEventListener('click',event=>run(event.currentTarget,'approve-and-publish'))" in source
    assert "← 上一张" in source
    assert "下一张 →" in source
    assert "grammar-highlight" in source
    assert "中文翻译" in source
    assert "例句 reading" in source
    assert "语法意思" in source


def test_connection_list_and_detail_preserve_the_active_category():
    source = (STATIC / "app.js").read_text(encoding="utf-8")

    assert 'href="#/connections/${item.id}?${params}"' in source
    assert 'escapeHtml(workflowReturn||`#/connections?${context}`)' in source
    assert "data-return-connection" in source
    assert "history.replaceState" in source
    assert "connection-review-queue" in source
    assert "showDetail(view" in source
    assert "正在加载接续练习" in source


def test_connection_detail_supports_delete_and_returning_published_to_approved():
    source = (STATIC / "app.js").read_text(encoding="utf-8")

    assert "data-delete-connection" in source
    assert "删除卡片" in source
    assert "data-return-approved-connection" in source
    assert "放入待发布" in source
    assert "/return-to-approved?expected_version=" in source
    assert "method:'DELETE'" in source
    assert "location.hash='/connections?view=publish'" not in source
    assert "location.hash='/connections?view=published'" not in source


def test_connection_learning_fields_are_grouped_with_generation_details():
    source = (STATIC / "app.js").read_text(encoding="utf-8")
    preview, details = source.split('<article class="review-panel"><h2>生成说明</h2>', 1)

    assert 'class="question-metadata"' not in preview.rsplit('<article class="review-panel"><h2>题目预览</h2>', 1)[1]
    assert 'class="question-metadata"' in details


def test_connection_list_supports_search_source_level_and_bulk_actions():
    source = (STATIC / "app.js").read_text(encoding="utf-8")

    assert 'data-connection-search' in source
    assert 'data-connection-source' in source
    assert 'data-connection-level' in source
    assert 'data-select-connection-exercise' in source
    assert 'data-select-all-exercises' in source
    assert 'data-bulk-delete-connections' in source
    assert 'data-bulk-publish-connections' in source
    assert 'data-bulk-pending-connections' in source
    assert '批量删除' in source
    assert '批量发布' in source
    assert '批量放入待发布' in source
