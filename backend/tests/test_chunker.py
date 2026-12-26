"""Chunking: a chapter heading does not leak into the section before it."""

from app.rag.chunker import chunk_markdown


def test_chapter_heading_is_not_part_of_previous_section() -> None:
    md = (
        "## §4 Overtime\n### §4.3 Overtime pay\nPaid at 1.5x.\n\n"
        "## §5 Attendance\n### §5.1 Lateness\nLate."
    )
    first, second = chunk_markdown("Handbook", md)
    assert first.text == "§4.3 Overtime pay\nPaid at 1.5x."
    assert second.text == "§5.1 Lateness\nLate."
