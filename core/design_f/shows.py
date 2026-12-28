"""Our own shows, in one place for /media and /podcasts.

Checked on 27 Dec 2026: every video below exists and is on the channel named here, and every link opens. The old page
credited The Bitcoin Boomers to two people who do not host it, and linked a YouTube address and a Spotify page that do
not exist; the show's own site (thebitcoinboomers.com) is the source for its hosts and links here.
"""
import html
import re
import urllib.request

from . import net

BOOMERS_CHANNEL = 'UCOp_-d0z7r-s02CWsJTbVoA'

SERIES = (
    {'key': 'everything_21m', 'title': 'Everything Divided by 21 Million', 'who': 'Matty Ice and Knut Svanholm', 'book': 'everything-divided-by-21-million',
     'about': 'Knut Svanholm talks through his book one idea at a time: what a fixed supply does to time, energy, property and people.',
     'episodes': (('FA8tvWEydcA', 'Time'), ('VDordtHAJhg', 'Alchemy'), ('yKbQq66AInU', 'Ownership'), ('rkTbEpAOADI', 'Energy'), ('qG2xYvTVkw0', 'Morality'),
                  ('v7xZPqcXyLk', 'Memetics'), ('RZv_1Qcqik4', 'Symbiosis'), ('UlYSv9SwQGk', 'Violence'), ('_ygND311kVE', 'Deflation'),
                  ('Nf0LtAk4VBs', 'Adoption'), ('Gt8ycm3-NV8', 'Transition'), ('yxpn4Bh6ngI', 'Inevitable'))},
    {'key': 'big_print', 'title': 'The Big Print', 'who': 'Matty Ice and Lawrence Lepard', 'book': 'the-big-print',
     'about': 'Lawrence Lepard on money printing, what it does to savings and wages, and why he thinks sound money is the way out.',
     'episodes': (('W09CNU_q6Yo', 'Why Fixing the Money Is the Only Way'), ('tnthM3uaHbI', 'How Govt Stole 98.5% Since 1971'), ('FRH5w_joMP0', 'How Inflation Steals Your Life'),
                  ('JLjG8jAJxbw', 'The Path to Pure Fiat'), ('tq_ZYhpW4Vw', 'How Powell & Yellen Broke It'), ('Sjp-Kaic2CE', 'Austrian vs Keynesian'),
                  ('n6Bi8Kf6ar0', 'The Sovereign Currency Bubble'), ('M3M61rLBTl0', "Bitcoin Is God's Gift"), ('uzUEJZ38RV8', 'Bitcoin & Real Estate'),
                  ('y9snxWoEkaU', 'End of Centralized Power'), ('hKa8lRDwIos', 'Digital Scarcity'), ('FyMWELymqAM', 'Fix the Money, Fix the World'))},
    {'key': 'daylight_robbery', 'title': 'Daylight Robbery', 'who': 'Matty Ice and Dominic Frisby', 'book': 'daylight-robbery',
     'about': 'Dominic Frisby on how taxes shaped history, from ancient empires to modern governments and what comes next.',
     'episodes': (('ZCc78wvwd6U', 'The Hidden History of Taxation'), ('j_V3fjvEuS0', 'How Taxes Shaped Civilization'), ('W_TNwftaVMk', 'Death, Taxes, or Islam'),
                  ('3VDVbbSZYPc', "The Peasants' Revolt"), ('brho571r5rY', 'Tax Wars That Created Nations'), ('zltb_tXZiWI', 'How the Richest Controlled Nations'),
                  ('0MDv0d-3t_k', 'How Tariffs Caused Civil War'), ('Ym5W3t9WvB8', 'The Birth of Big Government'), ('YUHM88mtRxU', 'Hitler, Banks & Nations'),
                  ('LcIT9Tgbkm8', 'How Govts Silently Rob You'), ('VRSXUD4L2eA', 'Digital Nomads & Borderless Money'), ('1OAn6QDSsJs', 'How Data & AI Reshape Taxation'),
                  ('xPPbMsz8qso', 'The Perfect Tax System'))},
    {'key': 'genesis_book', 'title': 'The Genesis Book', 'who': 'Matty Ice and Aaron van Wirdum', 'book': 'the-genesis-book',
     'about': 'Aaron van Wirdum on the economists, hackers and cypherpunks whose work Bitcoin was built from.',
     'episodes': (('3TslgynKeaA', 'Austrian Economics & Money'), ('PFi6no-0wSE', 'Neutral Money & Denationalization'), ('PLWhV1JBfCA', 'Free and Open Source Software'),
                  ('J5b24c0QzCE', 'Cryptography & Spies'), ('FzrKToH9AT0', 'eCash & Timestamps'), ('c3Nafsnts-Q', 'The Extropians & High Tech Hayekians'),
                  ('wDUePxNsgLs', 'The Rise of the Cypherpunks'), ('WB5-IR5xrAE', 'Hashcash & Bit Gold'), ('vydVrF07QGA', 'B-money and RPOW'),
                  ('VDdc67_HnVE', "Bitcoin's Revolutionary Origins"))},
)

CYPHERPUNKD_LINKS = (('YouTube', 'https://www.youtube.com/@Cypherpunkd_Podcast'), ('Apple Podcasts', 'https://podcasts.apple.com/us/podcast/cypherpunkd/id1770567056'))
BOOMERS_LINKS = (('YouTube', 'https://www.youtube.com/@BTCBoomers'), ('Apple Podcasts', 'https://podcasts.apple.com/us/podcast/the-bitcoin-boomers/id1853058330'),
                 ('Fountain', 'https://fountain.fm/show/kHBRZl0Mb0MGWMELtjw4'), ('X', 'https://x.com/boomer_btc'), ('Website', 'https://thebitcoinboomers.com'))
BOOMERS_HOSTS = 'Gary Leland, Lawrence Lepard, Bob Burnett and George Bodine'

# Shown until the channel's own list has been read once.
_BOOMERS = [{'id': i, 'title': t, 'date': d, 'about': [], 'chapters': []} for i, t, d in (
    ('NIKCYurWli8', "What Happens If AI Breaks Bitcoin's Security?", '2026-12-26'),
    ('1W5YIKb-9cs', 'America Has a $12 Trillion Problem. And You’re Going to Pay for It.', '2026-12-21'),
    ('bq30UQehJ2o', 'Bitcoin Crashed 66%: Here’s What They’re Not Telling You', '2026-12-15'),
    ('G1p496fYirM', 'How Broken Money Created the AI Bubble', '2026-12-10'),
    ('AgmLLk57TS8', 'The $1.5 Trillion AI Scare: How to Prepare for What’s Next', '2026-12-08'),
    ('kmLxrqW_g4o', 'Why Bitcoin’s Biggest Fear Is Its Biggest Opportunity', '2026-12-07'))]
_FEED = {'id': r'<yt:videoId>([\w-]{11})<', 'title': r'<title>([^<]+)<', 'date': r'<published>(\d{4}-\d\d-\d\dT[\d:+]+)', 'text': r'<media:description>([^<]*)<'}


def _notes(text):
    """The part of a video's text that is about this episode. The rest (panel, links, sponsors) is the same under every video."""
    about, chapters = [], []
    for line in re.split(r'\n\s*(?:The Bitcoin Boomers is a panel|Your hosts:)', text)[0].splitlines():
        line = line.strip()
        at = re.match(r'(?:(\d+):)?(\d?\d):(\d\d)\s*[-–—]?\s*(\S.*)$', line)
        if at:
            chapters.append({'at': f'{int(at[1] or 0) * 60 + int(at[2])}:{at[3]}', 's': int(at[1] or 0) * 3600 + int(at[2]) * 60 + int(at[3]), 'title': at[4][:120]})
        elif line and 'http' not in line and not re.fullmatch(r'chapters:?', line, re.I):
            about.append(line)
    return about[:12], chapters[:40]


def _read_boomers():
    """The feed holds the last 15 videos. Older ones stay in our list, so that an episode page keeps its address. Shorts are left out."""
    req = urllib.request.Request(f'https://www.youtube.com/feeds/videos.xml?channel_id={BOOMERS_CHANNEL}', headers={'User-Agent': 'website/1.0'})
    with urllib.request.urlopen(req, timeout=15) as r:
        feed = r.read(1_000_000).decode('utf-8')
    new = []
    for entry in feed.split('<entry>')[1:]:
        found = {k: re.search(p, entry) for k, p in _FEED.items()}
        if all(found.values()) and '/shorts/' not in entry:
            e = {k: html.unescape(m[1]).strip() for k, m in found.items()}
            e['about'], e['chapters'] = _notes(e.pop('text'))
            new.append(e)
    if not new:
        raise ValueError('no videos in the feed')
    seen = {e['id'] for e in new}
    return (new + [e for e in boomers() if e['id'] not in seen])[:300]


def boomers(limit=None):
    """The show's episodes, newest first. The page never waits for YouTube."""
    entry = net.cached('boomers', _read_boomers, 3600, 400 * 86400)
    return (entry['value'] if entry else _BOOMERS)[:limit]


def of_book(slug):
    """The address of the series about a book, or ''."""
    return next((f"/podcasts#{s['key']}" for s in SERIES if s['book'] == slug), '')


def poster(video, size='mqdefault'):
    """YouTube's picture for a video: mqdefault is 320 x 180, maxresdefault 1280 x 720."""
    return f'https://i.ytimg.com/vi_webp/{video}/{size}.webp'
