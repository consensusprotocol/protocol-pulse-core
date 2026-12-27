#!/usr/bin/env python3
"""Signed-in browser state for the isolated preview, to photograph member pages.

Usage: session.py DB_COPY OUT_DIR     adds two test users to a COPY of the database and writes free.json and commander.json
(Playwright storage states). Start the preview from that copy afterwards. The key below is the preview's own
(tests/release/preview.sh); it signs nothing anywhere else.
"""
import datetime
import json
import sqlite3
import sys
from pathlib import Path

from flask import Flask
from flask.sessions import SecureCookieSessionInterface

db, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
if str(db).startswith('/home/ultron/protocol_pulse/'):
    sys.exit('refusing to write to the live database: pass a copy')
app = Flask(__name__)
app.secret_key = 'preview-only-secret-not-production-000000000000000000000000'
sign = SecureCookieSessionInterface().get_signing_serializer(app)
c = sqlite3.connect(db)
for tier in ('free', 'commander'):
    mail = f'qa-{tier}@example.org'
    c.execute('INSERT OR IGNORE INTO user (username, email, subscription_tier, is_admin, created_at) VALUES (?,?,?,0,?)',
              (f'qa-{tier}', mail, tier, datetime.datetime.utcnow().isoformat(' ')))
    uid = c.execute('SELECT id FROM user WHERE email=?', (mail,)).fetchone()[0]
    cookie = {'name': 'pp_session', 'value': sign.dumps({'_user_id': str(uid), '_fresh': True}), 'domain': '127.0.0.1', 'path': '/', 'expires': -1,
              'httpOnly': True, 'secure': False, 'sameSite': 'Lax'}
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{tier}.json').write_text(json.dumps({'cookies': [cookie], 'origins': []}))
    print(tier, 'user', uid, '->', out / f'{tier}.json')
c.commit()
