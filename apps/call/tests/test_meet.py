import pytest

import meet


def test_meet_bot_targets_the_named_agent() -> None:
    body = meet.bot_request("https://meet.google.com/abc-defg-hij", "signbridge")
    assert body["bot_name"] == "SignBridge"
    assert body["output_media"]["camera"]["config"]["agent_name"] == "signbridge"
    assert body["variant"]["google_meet"] == "web_4_core"


def test_meet_link_must_be_google_meet() -> None:
    with pytest.raises(ValueError):
        meet.bot_request("https://zoom.us/j/123")


def test_meet_needs_a_named_agent() -> None:
    with pytest.raises(ValueError):
        meet.bot_request("https://meet.google.com/abc-defg-hij", "")
