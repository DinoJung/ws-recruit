import re
from dataclasses import dataclass, field

FORBIDDEN_PHRASES = [
    "저는 ~한 사람입니다",
    "이러한 경험을 통해",
    "~에 이바지하겠습니다",
    "패러다임",
    "시너지",
    "혁신적인 변화",
    "글로벌 리더",
    "도전정신",
    "열정을 가지고",
    "~의 핵심 역량을 보유",
    "저는 열정적인",
    "뛰어난 커뮤니케이션 능력",
    "다양한 경험을 바탕으로",
]

KOREAN_SENTENCE_ENDINGS = [
    r"습니다[.!?]?",
    r"입니다[.!?]?",
    r"였습니다[.!?]?",
    r"겠습니다[.!?]?",
    r"합니다[.!?]?",
]

_ENDING_LABELS = [
    ("습니다", re.compile(r"습니다[.!?]?")),
    ("입니다", re.compile(r"입니다[.!?]?")),
    ("였습니다", re.compile(r"였습니다[.!?]?")),
    ("겠습니다", re.compile(r"겠습니다[.!?]?")),
    ("합니다", re.compile(r"합니다[.!?]?")),
]

_WILDCARD_CORES = {
    "저는 ~한 사람입니다": "한 사람입니다",
    "~에 이바지하겠습니다": "이바지하겠습니다",
    "~의 핵심 역량을 보유": "핵심 역량을 보유",
}


@dataclass
class ToneReport:
    has_forbidden: bool
    forbidden_found: list[str] = field(default_factory=list)
    sentence_ending_variety: float = 1.0
    consecutive_same_endings: int = 0
    char_count: int = 0


def validate_tone(text: str, forbidden_phrases: list[str] | None = None) -> ToneReport:
    phrases = forbidden_phrases if forbidden_phrases is not None else FORBIDDEN_PHRASES
    forbidden_found = [phrase for phrase in phrases if _phrase_in_text(phrase, text)]
    ending_variety, max_consecutive = _analyze_endings(text)

    return ToneReport(
        has_forbidden=bool(forbidden_found),
        forbidden_found=forbidden_found,
        sentence_ending_variety=ending_variety,
        consecutive_same_endings=max_consecutive,
        char_count=len(text),
    )


def _phrase_in_text(phrase: str, text: str) -> bool:
    core = _WILDCARD_CORES.get(phrase, phrase.replace("~", ""))
    return core in text


def _analyze_endings(text: str) -> tuple[float, int]:
    matches: list[tuple[int, str]] = []
    for label, pattern in _ENDING_LABELS:
        matches.extend((match.start(), label) for match in pattern.finditer(text))

    if not matches:
        return 1.0, 0

    endings = [label for _, label in sorted(matches, key=lambda item: item[0])]
    if len(endings) == 1:
        return 1.0, 1

    unique_count = len(set(endings))
    variety = (unique_count - 1) / (len(endings) - 1)

    max_run = 1
    current_run = 1
    for previous, current in zip(endings, endings[1:]):
        if previous == current:
            current_run += 1
        else:
            current_run = 1
        if current_run > max_run:
            max_run = current_run

    return variety, max_run
