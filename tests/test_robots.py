from pathlib import Path

import pytest
from protego import Protego

from app.tools import USER_AGENT


@pytest.mark.parametrize(
    "path,allowed",
    [
        ("/v0/showstories.json", True),
        ("/v0/item/42.json?print=pretty", True),
        ("/v0/item/42.html", False),
        ("/private", False),
    ],
)
def test_official_api_wildcards_and_end_anchors(path, allowed):
    rules = (Path(__file__).parent / "fixtures/firebase-robots.txt").read_text()
    assert Protego.parse(rules).can_fetch("https://hacker-news.firebaseio.com" + path, USER_AGENT) == allowed
