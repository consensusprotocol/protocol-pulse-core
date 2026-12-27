"""web-rc9: the Media page's book section keeps readable colours under the legacy light theme (GPT 2 0040 item 2)."""
from pathlib import Path

T = Path(__file__).resolve().parents[1] / 'templates' / 'media_hub.html'


def test_media_books_section_overrides_legacy_light_text_colours():
    s = T.read_text()
    for rule in ('[data-theme="light"] .bk{--bright:#f5f5f5}', '[data-theme="light"] .bk h2,[data-theme="light"] .bk h3{color:#f5f5f5}',
                 '[data-theme="light"] .bk p,[data-theme="light"] .bk li{color:var(--bk-text2)}',
                 '[data-theme="light"] .bk span{color:inherit}',
                 '[data-theme="light"] .bk a.bk-btn-buy{color:#f2f2f2}'):
        assert rule in s, rule
    # overrides are scoped to the book section only; no global light-theme rule is added
    assert '[data-theme="light"] p' not in s.replace('[data-theme="light"] .bk p', '')
