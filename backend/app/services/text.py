"""Text helpers shared by indexing and searching."""

import re
import unicodedata

PASSAGE_LENGTH = 700

WORD = re.compile(r"\w+")

# A blank line starts a new block, and so does a heading or a list item.
_BLOCK_BREAK = re.compile(r"\n\s*\n|\n(?=\s*(?:[-*•#]+|\d+[.)])\s)")
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])")

# Lines wrapped to fit a page are long. A short line followed by one that starts like a new
# sentence is a heading, a job title or a list entry, as in CVs and forms, so it stands alone.
SHORT_LINE = 60
_STARTS_NEW_LINE = re.compile(r"[A-Z0-9\"'(\[•]")
_CONTINUES = (",", ";", "-", "–", "(", "&", "/")

STOP_WORDS = frozenset(
    """
    a about an and any are as at be been but by can could did do does for from get had has have
    how i if in into is it its me my of on or our should so tell than that the their them then
    there these they this those to us was we were what when where which who whom whose why will
    with would you your
    """.split()
)


def fold(value: str) -> str:
    """Lowercase and drop accents, so "Café" and "cafe" compare equal."""
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def stem(word: str) -> str:
    """Trim common endings so "refunds" also finds "refund" and "refunded".

    Terms are matched as prefixes, so a rough cut is enough.
    """
    if word.endswith(("ss", "eed")):
        return word
    for suffix in ("ies", "ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word.removesuffix(suffix)
    return word


def search_terms(question: str) -> list[str]:
    """Reduce a question to the distinct words worth searching for."""
    shouting = question.isupper()
    terms: list[str] = []
    for word in WORD.findall(question):
        folded = fold(word)
        if len(folded) == 1 and not folded.isdigit():
            continue
        # "IT" and "US" in capitals are names, not filler, unless everything is in capitals.
        is_acronym = word.isupper() and not shouting
        if folded not in STOP_WORDS or is_acronym:
            terms.append(stem(folded))
    return list(dict.fromkeys(terms))


def split_sentences(value: str) -> list[str]:
    sentences: list[str] = []
    for block in _BLOCK_BREAK.split(value):
        for unit in _split_short_lines(block):
            unit = " ".join(unit.split())
            sentences.extend(part for part in _SENTENCE_BREAK.split(unit) if part)
    return sentences


def _split_short_lines(block: str) -> list[str]:
    lines = [line.strip() for line in block.split("\n") if line.strip()]
    units: list[list[str]] = []
    for index, line in enumerate(lines):
        previous = lines[index - 1] if index else None
        stands_alone = (
            previous is not None
            and len(previous) <= SHORT_LINE
            and not previous.endswith(_CONTINUES)
            and _STARTS_NEW_LINE.match(line)
        )
        if not units or stands_alone:
            units.append([line])
        else:
            units[-1].append(line)
    return [" ".join(unit) for unit in units]


def split_passages(value: str, max_length: int = PASSAGE_LENGTH) -> list[str]:
    """Group sentences into passages, one sentence per line."""
    passages: list[str] = []
    current: list[str] = []
    length = 0

    for sentence in split_sentences(clean(value)):
        for piece in _wrap(sentence, max_length):
            if current and length + len(piece) > max_length:
                passages.append("\n".join(current))
                current, length = [], 0
            current.append(piece)
            length += len(piece) + 1

    if current:
        passages.append("\n".join(current))
    return passages


def clean(value: str) -> str:
    # PDFs sometimes contain NULs and lone surrogates, which cannot be stored as UTF-8 text.
    value = value.encode("utf-8", errors="ignore").decode("utf-8").replace("\x00", "")
    return unicodedata.normalize("NFC", value.replace("\r\n", "\n").replace("\r", "\n"))


def _wrap(sentence: str, max_length: int) -> list[str]:
    """Break up text with no sentence endings, at a space where there is one."""
    pieces: list[str] = []
    while len(sentence) > max_length:
        cut = sentence.rfind(" ", 1, max_length)
        cut = cut if cut > 0 else max_length
        pieces.append(sentence[:cut].rstrip())
        sentence = sentence[cut:].lstrip()
    if sentence:
        pieces.append(sentence)
    return pieces
