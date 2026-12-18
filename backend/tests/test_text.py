from app.services.text import search_terms, split_passages, split_sentences


def test_search_terms_drops_filler_and_duplicates():
    assert search_terms("What is the refund policy for refunds?") == ["refund", "policy"]


def test_search_terms_ignores_case_accents_and_operators():
    assert search_terms('+Café* -"AI" (2024)') == ["cafe", "ai", "2024"]


def test_search_terms_is_empty_for_filler_only():
    assert search_terms("what is the") == []


def test_capitalised_acronyms_are_not_treated_as_filler():
    assert search_terms("Who is in the IT team?") == ["it", "team"]
    assert search_terms("WHAT IS THE REFUND POLICY") == ["refund", "policy"]


def test_wrapped_lines_are_joined_but_list_items_are_not():
    text = "Leave must be\nrequested early. It is paid.\n- First item\n- Second item"
    assert split_sentences(text) == [
        "Leave must be requested early.",
        "It is paid.",
        "- First item",
        "- Second item",
    ]


def test_short_lines_like_cv_headings_stay_separate():
    text = (
        "Communication and Presentation Skills\n"
        "INTERNSHIP EXPERIENCE\n"
        "Full Stack Developer\n"
        "• Built registration forms with React, which cut sign-up time by\n"
        "half for new users."
    )
    assert split_sentences(text) == [
        "Communication and Presentation Skills",
        "INTERNSHIP EXPERIENCE",
        "Full Stack Developer",
        "• Built registration forms with React, which cut sign-up time by half for new users.",
    ]


def test_passages_stay_within_the_limit_and_lose_nothing():
    text = "A sentence about shipping. " * 100 + "x" * 1500
    passages = split_passages(text)
    assert all(len(passage) <= 700 for passage in passages)
    assert "".join("".join(passages).split()) == "".join(text.split())


def test_unstorable_characters_are_removed():
    assert split_passages("Total\x00 due\ud800 now.") == ["Total due now."]
