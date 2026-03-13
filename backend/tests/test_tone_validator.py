import pytest

from app.services.llm.tone_validator import FORBIDDEN_PHRASES, ToneReport, validate_tone


def _matching_text_for_phrase(phrase: str) -> str:
    wildcard_examples = {
        "저는 ~한 사람입니다": "저는 성실한 사람입니다.",
        "~에 이바지하겠습니다": "입사 후 조직 성장에 이바지하겠습니다.",
        "~의 핵심 역량을 보유": "저는 문제 해결의 핵심 역량을 보유하고 있습니다.",
    }
    return wildcard_examples.get(phrase, f"이 문장은 {phrase} 표현을 포함합니다.")


def test_clean_text_passes() -> None:
    text = (
        "고객 문의가 반복되던 지점을 정리하고 응답 흐름을 다시 설계했습니다. "
        "이후 처리 시간이 줄었습니다."
    )

    report = validate_tone(text)

    assert isinstance(report, ToneReport)
    assert report.has_forbidden is False
    assert report.forbidden_found == []


@pytest.mark.parametrize("phrase", FORBIDDEN_PHRASES)
def test_each_forbidden_phrase_detected(phrase: str) -> None:
    report = validate_tone(_matching_text_for_phrase(phrase))

    assert report.has_forbidden is True
    assert report.forbidden_found == [phrase]


def test_multiple_forbidden_phrases() -> None:
    text = (
        "이러한 경험을 통해 팀의 패러다임을 바꾸고, "
        "조직 성장에 이바지하겠습니다."
    )

    report = validate_tone(text)

    assert report.forbidden_found == [
        "이러한 경험을 통해",
        "~에 이바지하겠습니다",
        "패러다임",
    ]


def test_char_count() -> None:
    text = "고객의 이탈 원인을 수치로 정리해 우선순위를 다시 잡았습니다."

    report = validate_tone(text)

    assert report.char_count == len(text)


def test_empty_text() -> None:
    report = validate_tone("")

    assert report.has_forbidden is False
    assert report.forbidden_found == []
    assert report.char_count == 0


def test_wildcard_phrase_han_saramimnida() -> None:
    report = validate_tone("저는 성실한 사람입니다.")

    assert "저는 ~한 사람입니다" in report.forbidden_found


def test_wildcard_phrase_ibaji() -> None:
    report = validate_tone("회사의 운영 안정화에 이바지하겠습니다.")

    assert "~에 이바지하겠습니다" in report.forbidden_found


def test_wildcard_phrase_haeksim_yeongnyang() -> None:
    report = validate_tone("저의 핵심 역량을 보유하고 있다는 점을 성과로 증명했습니다.")

    assert "~의 핵심 역량을 보유" in report.forbidden_found


def test_sentence_ending_metrics_capture_repetition() -> None:
    text = "문제를 정리했습니다. 원인을 분석했습니다. 대응안을 제시합니다."

    report = validate_tone(text)

    assert report.consecutive_same_endings == 2
    assert report.sentence_ending_variety == pytest.approx(0.5)
