from sqlalchemy.dialects import mysql

from app.models import Passage
from app.services.search import candidates_statement, highlight, rank


def passage(position: int, content: str) -> tuple[Passage, str]:
    return Passage(id=position, document_id=1, position=position, content=content), "handbook.txt"


def test_long_words_use_the_fulltext_index_and_short_ones_do_not():
    compiled = candidates_statement(["refund", "ai"], 7, [4]).compile(dialect=mysql.dialect())
    assert "AGAINST (%s IN BOOLEAN MODE)" in str(compiled)
    assert "REGEXP" in str(compiled)
    assert "refund*" in compiled.params.values()
    assert r"\bai\b" in compiled.params.values()
    assert "documents.owner_id = %s" in str(compiled)
    assert 7 in compiled.params.values()


def test_passage_covering_more_terms_ranks_first():
    results = rank(
        [
            passage(1, "Refund refund refund refund."),
            passage(2, "Offices close at six.\nA refund takes five days."),
        ],
        ["refund", "days"],
    )
    assert [item.passage.id for item in results] == [2, 1]
    assert results[0].answer == "A refund takes five days."


def test_candidates_without_a_whole_word_match_are_dropped():
    assert rank([passage(1, "He said the train was late.")], ["ai"]) == []


def test_highlight_keeps_the_original_text():
    text = "Our Café refunds orders 🎉 quickly."
    segments = highlight(text, ["cafe", "refund"])
    assert "".join(segment.text for segment in segments) == text
    assert [segment.text for segment in segments if segment.match] == ["Café", "refunds"]
