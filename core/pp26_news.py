from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urlsplit
from functools import lru_cache
from flask import render_template
from markupsafe import Markup
import hashlib,json,re
import books_registry
import features
root=Path(__file__).resolve().parents[1]
et=ZoneInfo('America/New_York')
def safe(s,image=False):
 try:
  u=urlsplit(s or '')
  if u.scheme=='https' and u.hostname and not u.username:
   if image:
    if u.hostname!='images.pexels.com' or not re.fullmatch('/photos/[0-9]+/[a-zA-Z0-9._-]+',u.path):return ''
    return 'https://images.pexels.com'+u.path+'?auto=compress&cs=tinysrgb&w=860'
   return s
 except ValueError:pass
 return ''
def entry(a):
 t=a.published_at or a.created_at
 if t.tzinfo is None:t=t.replace(tzinfo=timezone.utc)
 t=t.astimezone(et)
 slug=a.slug if re.fullmatch('[A-Za-z0-9_-]+',a.slug or '') else str(a.id)
 summary=' '.join(Markup(a.summary or '').striptags().split())
 if len(summary)>255:summary=summary[:249].rsplit(' ',1)[0]+'…'
 return dict(link='/articles/'+slug,title=a.title,source=safe(a.source_url),category=a.category or 'News',image=safe(a.cover_image_url,True),iso=t.isoformat(),stamp=t.strftime('%b %d, %Y · %I:%M %p ET'),summary=summary)
@lru_cache(maxsize=2)
def publication(p,mtime):
 try:
  import jsonschema
  d=json.loads(p.read_text())
  schema=json.loads((root/'core/pp26_schema.json').read_text())
  jsonschema.validate(d,schema,format_checker=jsonschema.FormatChecker())
  h=d.pop('checksum')
  if h!='sha256:'+hashlib.sha256(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest():return
  if d['approval_status']!='approved' or not d['approved_by'] or not d['approved_at']:return
  if not all(d[g]['granted'] is True and d[g]['actor'] and d[g]['at'] for g in ('editorial_approval','telegram_review_approval','public_publication_authorization')):return
  t=datetime.fromisoformat(d['published_at'].replace('Z','+00:00'))
  if t>datetime.now(timezone.utc):return
  return dict(url='https://www.youtube.com/watch?v='+d['youtube_video_id'],title=d['title']+' · '+t.astimezone(et).strftime('%b %d, %Y %I:%M %p ET'))
 except Exception:return
def home(rows):
 p=root/'data/publications/pulse_check/latest.json'
 try:ep=publication(p,p.stat().st_mtime_ns)
 except OSError:ep=None
 import os
 preview = None
 if os.environ.get('PP_STAGING') == '1' and os.environ.get('PP_BRIEF_PREVIEW') == '1':
  from brief_preview import snapshot
  preview = snapshot()['current']
 return render_template('news26.html',morning_preview=preview,stories=[entry(a) for a in rows],today=datetime.now(et).strftime('%A, %B %d'),books=[dict(b,cover_url=books_registry.cover_url(b)) for b in books_registry.load_registry()[:6]],episode=ep,short_v2=(__import__('web_v2').verified_media() if features.on('media_v2') else None),lib_v2=(__import__('web_v2').library_block() if features.on('home_library') else None))
