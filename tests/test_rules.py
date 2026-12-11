"""Tests for the offline rules."""
from grok_tw import rules


def test_video_becomes_the_taiwan_word():
    assert rules.rewrite_offline("這個視頻很清晰") == "這個影片很清晰"


def test_software_becomes_the_taiwan_word():
    assert rules.rewrite_offline("這個軟件很好用") == "這個軟體很好用"


def test_longer_terms_win_over_shorter_ones():
    assert rules.rewrite_offline("短視頻很快") == "短影音很快"


def test_halfwidth_comma_in_a_chinese_sentence_becomes_fullwidth():
    assert rules.rewrite_offline("這個方法很簡單, 而且很快") == \
        "這個方法很簡單，而且很快"


def test_halfwidth_punctuation_in_an_english_sentence_is_kept():
    assert rules.rewrite_offline("Hello, world") == "Hello, world"


def test_quoted_speech_is_left_alone():
    text = "他說「這個視頻不錯」，然後就走了"
    assert rules.rewrite_offline(text) == "他說「這個視頻不錯」，然後就走了"


def test_inline_code_is_left_alone():
    text = "呼叫 `render_video()` 來處理視頻"
    result = rules.rewrite_offline(text)
    assert "`render_video()`" in result
    assert "影片" in result


def test_urls_are_left_alone():
    text = "看這個 https://example.com/video?id=1 就好"
    assert rules.rewrite_offline(text) == text


def test_proper_names_are_left_alone():
    text = "他在微信視頻號上po文"
    assert rules.rewrite_offline(text) == text


def test_numbers_are_kept_exactly():
    text = "2026 年 3 月 31 日，價格 1,280 元"
    assert rules.rewrite_offline(text) == text


def test_filler_phrases_are_removed():
    result = rules.rewrite_offline("總的來說，這個方法值得一試。")
    assert result == "這個方法值得一試。"


def test_connectives_at_the_start_of_a_line_are_removed():
    result = rules.rewrite_offline("首先打開設定\n然後選擇網路")
    assert result.startswith("打開設定")


def test_a_term_that_is_being_discussed_is_not_replaced():
    text = "最近很多人談水平這個詞，其實沒有定論"
    assert rules.rewrite_offline(text) == text


def test_the_report_lists_what_changed():
    notes = rules.changes("這個視頻的軟件")
    assert any("視頻" in note for note in notes)
    assert any("軟件" in note for note in notes)
