from types import SimpleNamespace as Block

from app.models import Passage
from app.services.answers import build_answer
from app.services.retrieval import Retrieved, fuse


def retrieved(passage_id: int, text: str, page: int | None = None) -> Retrieved:
    passage = Passage(id=passage_id, document_id=3, position=0, page=page, content=text)
    return Retrieved(passage, "handbook.pdf", 0.1)


def cite(index: int) -> Block:
    return Block(type="char_location", document_index=index, cited_text="...")


def test_fusion_favours_passages_found_by_both_methods():
    assert [item for item, _ in fuse([1, 2, 3], [3, 4])][:2] == [3, 1]


def test_sources_are_numbered_in_the_order_the_answer_cites_them():
    passages = [retrieved(10, "Leave is 25 days."), retrieved(11, "Refunds take ten days.", 2)]
    content = [
        Block(type="thinking", thinking=""),
        Block(type="text", text="Refunds take ten working days", citations=[cite(1)]),
        Block(type="text", text=" and leave is 25 days", citations=[cite(0), cite(1)]),
        Block(type="text", text=".", citations=None),
    ]

    parts, sources = build_answer(content, passages)

    assert [(part.text, part.sources) for part in parts] == [
        ("Refunds take ten working days", [1]),
        (" and leave is 25 days", [2, 1]),
        (".", []),
    ]
    assert [(s.number, s.passage_id, s.page) for s in sources] == [(1, 11, 2), (2, 10, None)]


def test_an_answer_without_citations_has_no_sources():
    parts, sources = build_answer(
        [Block(type="text", text="The documents do not say.", citations=None)],
        [retrieved(10, "Leave is 25 days.")],
    )
    assert [part.text for part in parts] == ["The documents do not say."]
    assert sources == []
