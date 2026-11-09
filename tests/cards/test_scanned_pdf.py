from omedetou_cards.scanned_pdf import PageResult, detect_printed_pages


def test_detects_footer_page_numbers_at_left_center_or_right():
    pages = [
        PageResult(79, "内容", ("59",), "N1"),
        PageResult(80, "内容", ("60",), "N1"),
        PageResult(81, "内容", ("61",), "N1"),
    ]
    contexts = detect_printed_pages(pages, declared_level="N2")
    assert [item.printed_page for item in contexts] == [59, 60, 61]
    assert all(item.level == "N2" for item in contexts)
    assert all(any("N1" in issue and "N2" in issue for issue in item.issues) for item in contexts)


def test_infers_only_one_missing_page_between_sequential_neighbors():
    pages = [
        PageResult(79, "A", ("59",), None),
        PageResult(80, "B", (), None),
        PageResult(81, "C", ("61",), None),
        PageResult(82, "D", (), None),
        PageResult(83, "E", (), None),
        PageResult(84, "F", ("64",), None),
    ]
    contexts = detect_printed_pages(pages, declared_level="N2")
    assert contexts[1].printed_page == 60 and contexts[1].status == "inferred"
    assert contexts[3].printed_page is None and contexts[3].status == "unresolved"
    assert contexts[4].printed_page is None and contexts[4].status == "unresolved"


def test_replaces_single_ocr_outlier_when_next_two_pages_are_sequential():
    pages = [
        PageResult(99, "A", ("179",), None),
        PageResult(100, "B", ("80",), None),
        PageResult(101, "C", ("81",), None),
    ]
    contexts = detect_printed_pages(pages, declared_level="N2")
    assert [item.printed_page for item in contexts] == [79, 80, 81]
    assert contexts[0].status == "inferred"
    assert any("179" in issue and "79" in issue for issue in contexts[0].issues)
