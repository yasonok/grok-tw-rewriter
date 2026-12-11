"""More edge cases: unicode, mixed scripts and size limits. Fully offline."""
import pytest

from grok_tw import rewriter, rules


@pytest.mark.parametrize(
    "text",
    ["🐟", "\u200b", "a\x00b", "\x00", "\x00視頻\x00", "\r\n\r\n", "　　"],
)
def test_odd_characters_never_crash(text):
    assert isinstance(rules.rewrite_offline(text), str)


def test_a_nul_character_in_the_input_is_preserved():
    assert "\x00" in rules.rewrite_offline("a\x00b 視頻")
    assert "影片" in rules.rewrite_offline("a\x00b 視頻")


def test_a_very_long_text_is_processed_and_fully_localized():
    text = "這個視頻的軟件很好用，" * 20000
    out = rules.rewrite_offline(text)
    assert "視頻" not in out and "軟件" not in out
    assert out.count("影片") == 20000


def test_emoji_next_to_chinese_survives():
    out = rules.rewrite_offline("這個視頻很棒🎉,真的")
    assert "🎉" in out and "影片" in out


def test_a_simplified_chinese_text_does_not_crash_and_is_kept_readable():
    out = rules.rewrite_offline("这个视频很好")
    assert isinstance(out, str) and out


def test_mixed_english_and_chinese_keeps_english_punctuation():
    out = rules.rewrite_offline("Hello, world. 這個視頻很好, 真的")
    assert "Hello, world." in out
    assert "影片" in out


def test_already_fullwidth_text_is_left_alone():
    text = "這是一段正常的文字，沒有需要改的地方。"
    assert rules.rewrite_offline(text) == text


def test_rewriting_twice_gives_the_same_result():
    once = rules.rewrite_offline("這個視頻的軟件很難用, 但是很快")
    assert rules.rewrite_offline(once) == once


def test_none_is_treated_as_empty_text():
    assert rewriter.rewrite(None, use_api=False)["text"] == ""


def test_the_model_pass_receives_the_original_chinese_text_unchanged():
    seen = {}

    def fake(messages):
        seen["user"] = messages[-1]["content"]
        return "好"

    text = "這個視頻🐟很好"
    rewriter.rewrite(text, use_api=True, chat_fn=fake)
    assert seen["user"] == text
