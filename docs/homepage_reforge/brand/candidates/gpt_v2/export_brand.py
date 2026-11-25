from pathlib import Path
import math, hashlib, json, io, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter
import cairosvg
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
R=Path(__file__).resolve().parent
O='#F7931A'; D='#141C18'; I='#F6F3EB'; G='#67D8A0'; S='#A4B8AD'; L='#A95808'
# Optical reconstruction of supplied 500px original; centerline, not original vector.
P='M35 288 H60 C91 288 102 267 116 239 C126 217 139 215 149 236 C158 254 169 323 178 343 C184 357 192 351 199 326 L240 120 C245 94 258 98 264 122 L306 377 C311 407 320 408 328 378 L355 245 C361 216 374 215 385 236 C400 264 412 288 443 288 H465'
# coordinates tightly enclose mark at medium weight.
VB='22 88 456 332'; SW=20
FONTROOT=Path('/usr/share/fonts/opentype/inter')
fonts={k:TTFont(FONTROOT/f'InterDisplay-{v}.otf') for k,v in [('bold','Bold'),('medium','Medium'),('regular','Regular'),('semi','SemiBold')]}
def textpath(s,size,weight='bold',tracking=0):
 f=fonts[weight]; cmap=f.getBestCmap(); gs=f.getGlyphSet(); up=f['head'].unitsPerEm; scale=size/up; x=0; paths=[]
 for c in s:
  g=cmap[ord(c)]; pen=SVGPathPen(gs); gs[g].draw(TransformPen(pen,(scale,0,0,-scale,x,0))); paths.append(pen.getCommands()); x+=f['hmtx'][g][0]*scale+tracking
 return ' '.join(paths), x-tracking

def tx(s,x,y,size,fill=I,weight='bold',tracking=0,align='left'):
 p,w=textpath(s,size,weight,tracking); x-=w/2 if align=='center' else w if align=='right' else 0
 return f'<path d="{p}" fill="{fill}" transform="translate({x:.3f} {y:.3f})"/>'
def mark(color=O,sw=SW): return f'<path d="{P}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
def placed(x,y,w,color=O,sw=SW):
 scale=w/456
 return f'<g transform="translate({x} {y}) scale({scale}) translate(-22 -88)">{mark(color,sw)}</g>'
def svg(w,h,body,vb=None): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb or f"0 0 {w} {h}"}">{body}</svg>'
def put(name,data):
 p=R/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data);return p

def png(name,source,w=None,h=None):
 p=R/name;p.parent.mkdir(parents=True,exist_ok=True);cairosvg.svg2png(bytestring=source.encode(),write_to=str(p),output_width=w,output_height=h);return p

def export(name,s,w=None,h=None): put(name+'.svg',s);png(name+'.png',s,w,h)
def word(x,y,size,light=False,withmark=True):
 a,b=('#141C18',L) if light else (I,O); p,w=textpath('Protocol',size,'semi',-size*.035); start=x
 if withmark:
  mw=size*1.52; x+=mw+size*.33; m=placed(start,y-size*.83,mw,b,SW)
 else:m=''
 return m+tx('Protocol',x,y,size,a,'semi',-size*.035)+tx('Pulse',x+w-size*.01,y,size,b,'semi',-size*.035)
def square(n,compact=False,back=None,maskable=False):
 body=f'<rect width="{n}" height="{n}" fill="{back}"/>' if back else ''
 if compact:
  body+=f'<path d="M{n*.12} {n*.55} H{n*.34} L{n*.46} {n*.20} Q{n*.50} {n*.12} {n*.54} {n*.28} L{n*.66} {n*.79} L{n*.77} {n*.55} H{n*.88}" fill="none" stroke="{O}" stroke-width="{n*.095}" stroke-linecap="round" stroke-linejoin="round"/>'
 else:
  w=n*(.70 if maskable else .76 if back else .90); body+=placed((n-w)/2,(n-w*332/456)/2,w,O,SW if n>48 else 29)
 return svg(n,n,body)
# Masters
for name,c in [('heartbeat-orange',O),('heartbeat-light-surface',L),('heartbeat-ivory',I),('heartbeat-charcoal',D)]:
 s=svg(456,332,mark(c),VB);put('master/'+name+'.svg',s)
 for w in [512,1024,2048,4096]:png(f'logos/{name}-{w}.png',s,w,round(w*332/456))
for light in [False,True]:
 suffix='light-surface' if light else 'dark-surface'; color=L if light else O; fg=D if light else I
 export('master/lockup-horizontal-'+suffix,svg(1000,180,word(28,121,100,light)),2000,360)
 export('master/wordmark-'+suffix,svg(800,155,word(20,111,105,light,False)),1600,310)
 _,a=textpath('Protocol',96,'semi',-96*.035);_,b=textpath('Pulse',96,'semi',-96*.035)
 export('master/lockup-stacked-'+suffix,svg(1000,680,placed(290,35,420,color)+word((1000-a-b)/2,515,96,light,False)),2000,1360)
# Physically inspired tube shading: rounded cross section, normal field and specular reflection.
# Same SVG centerline; raster shading, no AI or texture source.
def dimensional(n):
 s=square(n); # mask is the exact flat mark in the same square geometry
 mask=np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode()))).convert('RGBA'))[:,:,3]
 inside=mask>127; dist=distance_transform_edt(inside).astype(np.float32)
 radius=n*.90/456*SW/2; z=np.sqrt(np.clip(1-(1-np.minimum(dist/radius,1))**2,0,1)); z=gaussian_filter(z,max(.5,n/2000))
 gy,gx=np.gradient(z*radius); norm=np.sqrt(gx*gx+gy*gy+1); nx=-gx/norm;ny=-gy/norm;nz=1/norm
 diffuse=np.maximum(0,nx*(-.42)+ny*(-.62)+nz*.66); spec=np.maximum(0,nx*(-.25)+ny*(-.37)+nz*.895)**24
 edge=np.clip(dist/(radius*.23),0,1); band=np.clip(.15+.85*diffuse,0,1)
 rgb=np.zeros((n,n,4),dtype=np.uint8)
 for j,(dark,bright) in enumerate([(139,255),(51,166),(2,33)]):
  val=dark+(bright-dark)*band;val=val*(.77+.23*edge)+spec*(105 if j==0 else 130 if j==1 else 125);rgb[:,:,j]=np.clip(val,0,255).astype('uint8')
 rgb[:,:,3]=mask
 return Image.fromarray(rgb,'RGBA')
(R/'signature').mkdir(exist_ok=True)
hero=dimensional(2048); hero.save(R/'signature/heartbeat-dimensional-2048.png')
for n in [512,1024,4096]:hero.resize((n,n),Image.Resampling.LANCZOS).save(R/f'signature/heartbeat-dimensional-{n}.png')
# Icons, avatar, favicon
for n in [16,32,48,64,96,128,180,192,256,512]:png(f'web/favicon-{n}.png',square(n,n==16))
put('web/favicon.svg',square(64));Image.open(R/'web/favicon-48.png').save(R/'web/favicon.ico',format='ICO',sizes=[(16,16),(32,32),(48,48)],append_images=[Image.open(R/'web/favicon-16.png'),Image.open(R/'web/favicon-32.png')])
for n in [180,192,512]:
 png(f'web/icon-{n}.png',square(n,back=D));png(f'web/icon-maskable-{n}.png',square(n,back=D,maskable=True))
put('web/site.webmanifest.example.json',json.dumps({'name':'Protocol Pulse','short_name':'ProtocolPulse','theme_color':D,'background_color':D,'icons':[{'src':f'icon-{n}.png','sizes':f'{n}x{n}','type':'image/png','purpose':'any'} for n in [192,512]]+[{'src':f'icon-maskable-{n}.png','sizes':f'{n}x{n}','type':'image/png','purpose':'maskable'} for n in [192,512]]},indent=2))
for n in [400,800,1024,2048]:png(f'avatars/avatar-flat-{n}.png',square(n,back=D))
for name,n in [('x',400),('youtube',800),('linkedin',400),('facebook',1024),('instagram',1024),('tiktok',1024),('telegram',1024),('nostr',1024)]:png(f'avatars/{name}-profile-{n}.png',square(n,back=D))
a=Image.new('RGBA',(2048,2048),D);a.alpha_composite(hero.resize((1720,1720),Image.Resampling.LANCZOS),(164,164));a.convert('RGB').save(R/'avatars/OPTIONAL-dimensional-avatar-2048.png')
for c,n in [(O,'orange'),(I,'ivory'),(D,'charcoal')]:png('web/watermark-'+n+'.png',svg(456,332,mark(c),VB),1024,746)
# Clean atmospheric background. Actual text is outlined vector, not dependent on font availability in viewers.
def backdrop(w,h,light=False):
 bg=I if light else D; line='#668675' if light else '#65947C';
 s=f'<defs><linearGradient id="base" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{bg}"/><stop offset="1" stop-color="{"#E4EADF" if light else "#20382B"}"/></linearGradient><radialGradient id="sun"><stop stop-color="{O}" stop-opacity=".16"/><stop offset="1" stop-color="{O}" stop-opacity="0"/></radialGradient></defs><rect width="{w}" height="{h}" fill="url(#base)"/><ellipse cx="{w*.83}" cy="{h*.79}" rx="{w*.49}" ry="{h*.86}" fill="url(#sun)"/>'
 return s

def banner(w,h,kind,light=False):
 bg=backdrop(w,h,light);fg=D if light else I;ac=L if light else O;sub='#35644B' if light else '#A8D5BC'
 if kind=='youtube':
  # entire copy group inside 1544 x 423 centered safe area at 2560 x 1440
  x=w*.225; y=h*.465; size=w*.032; logo=w*.019; copy=w*.014; mw=w*.15; mx=w*.625;my=h*.46
 elif kind=='linkedin':
  x=w*.28;y=h*.56;size=w*.035;logo=w*.015;copy=w*.014;mw=w*.15;mx=w*.79;my=h*.25
 elif kind=='x':
  x=w*.21;y=h*.50;size=w*.039;logo=w*.022;copy=w*.018;mw=w*.17;mx=w*.77;my=h*.29
 else:
  x=w*.085;y=h*.50;size=w*.047;logo=w*.024;copy=w*.022;mw=w*.22;mx=w*.74;my=h*.36
 if kind=='youtube': y=h*.515
 # X and LinkedIn: clear avatar overlay left; headline fitted to width before art.
 maxwidth=mx-x-w*.025
 _,tw=textpath('The future is happening.',size,'bold',-size*.045)
 if tw>maxwidth:size*=maxwidth/tw
 bg+=word(x,y-size*1.33,logo,light)
 bg+=tx('The future is happening.',x,y,size,fg,'bold',-size*.045)
 bg+=tx('Money. Technology. Freedom.',x,y+copy*1.75,copy,sub,'medium',-copy*.015)
 bg+=placed(mx,my,mw,ac,SW)
 return svg(w,h,bg)
for name,w,h,k in [('x-header',1500,500,'x'),('youtube-banner',2560,1440,'youtube'),('linkedin-company-cover',1512,256,'linkedin'),('facebook-cover',1920,1080,'facebook'),('nostr-banner',1500,500,'x'),('open-graph',1200,630,'og'),('universal-header',3000,1000,'x')]:
 export(f'banners/{name}-{w}x{h}',banner(w,h,k));
 # separate light alternative for primary formats
 if name in ('x-header','youtube-banner','open-graph'):export(f'banners/{name}-ivory-{w}x{h}',banner(w,h,k,True))
# Reusable editorial title card templates. No fake facts or dates.
for w,h in [(1080,1080),(1920,1080),(1080,1920)]:
 x=w*.08; y=h*.12; size=w*.075; body=backdrop(w,h)+word(x,y,w*.04)+placed(w*.55,h*.47,w*.35,O)+tx('The future',x,h*.40,size,I,'bold',-size*.04)+tx('is happening.',x,h*.40+size*1.12,size,I,'bold',-size*.04)+tx('Money. Technology. Freedom.',x,h*.40+size*1.85,w*.032,'#A8D5BC','medium')+tx('PROTOCOLPULSE.IO',x,h*.91,w*.018,S,'medium',w*.0015)
 export(f'templates/brand-card-{w}x{h}',svg(w,h,body))
# style tokens and local implementation notes
put('master/tokens.json',json.dumps({'brand':{'orange':O,'forest_charcoal':D,'warm_ivory':I,'living_green':G,'mineral_sage':S,'signal_red':'#D94A45'},'functional':{'orange_on_light':L,'green_on_light':'#326B4E','muted_on_light':'#52675B','warning_on_light':'#A52E2A','warning_on_dark':'#FF7770','on_orange':D}},indent=2))
put('README.md','''# Protocol Pulse / independent brand candidate

The future is happening. / Money. Technology. Freedom.

V2: clean gradient backgrounds only; contour lines and horizontal horizon rule removed from every banner and card.

Start with `master/heartbeat-orange.svg`, `master/lockup-horizontal-dark-surface.svg`, and `web/favicon.ico`. The official identity is the flat mark; the dimensional mark is optional campaign art. The geometry is an optical reconstruction from the supplied original red 500px PNG, not a recovered original SVG. The main stroke is 20 units in the original 500-unit coordinate space. The tiny 16px icon is an optical simplification; 32–48px use a slightly heavier stroke. Never use the dimensional mark as the default favicon or avatar.

Colors: #F7931A orange, #141C18 charcoal, #F6F3EB ivory, #67D8A0 green, #A4B8AD sage; red for errors. Use dark text on orange buttons; use darker orange and green on light surfaces. Use Inter for corporate identity/UI, Fraunces for editorial display and JetBrains Mono for quantitative data (editorial and data fonts not included). Wordmarks and banners have outlined text, no font files included. Maintain clear space of at least one stroke width around mark; do not stretch or rotate. Use a flat mark for watermark and app icon. Keep the pulse centered in circular avatars. Do not use the mark as a data chart.

Exports: SVG vector masters, transparent PNGs, ICO, PWA examples, avatars, banners, share cards. The dimensional artwork is generated from the same geometry with a rounded cross-section lighting model; the 4096px export is resampled from the 2048px render. No external imagery, inference or stock licensing needed. All files are staged only. No account/site changes. Review actual platform crops before publishing.

Reproduce with Python 3, CairoSVG, Pillow, NumPy, SciPy, fontTools, and locally installed Inter Display OTF fonts. Run `python export_brand.py` in the kit directory. Fonts are not distributed. SVG text is outlined. SHA-256 manifest covers delivered files excluding itself and ZIP. Exact raster bytes may differ between library versions.

Platform specs checked 2026-11-25: X 1500x500 header and 400x400 avatar (https://help.x.com/en/managing-your-account/common-issues-when-uploading-profile-photo); YouTube 2560x1440 with centered 1544x423 scaled safe area (https://support.google.com/youtube/answer/10456525); LinkedIn company 1512x256 and 400x400 (https://www.linkedin.com/help/lms/answer/a567368). Facebook and Nostr crops, Instagram/TikTok/Telegram avatar specifications are conservative working exports, not independently verified platform requirements. Check in-app previews. OG 1200x630 is a common convention. The universal header is a source alternative.

Integration: preserve D/E, use approved vector as shared tokenized identity, no pipeline or production changes without separate approval. This is an independent candidate, not an assertion that Claude's existing canonical vector matches this reconstruction.
''')
# preview sheet generated from final exports
font=lambda n:ImageFont.truetype(str(FONTROOT/'InterDisplay-SemiBold.otf'),n)
W,H=1800,1460; sheet=Image.new('RGB',(W,H),D);dr=ImageDraw.Draw(sheet)
dr.text((64,42),'PROTOCOL PULSE / IDENTITY SYSTEM',font=font(26),fill=S);dr.text((64,91),'The future is happening.',font=font(64),fill=I);dr.text((66,170),'Money. Technology. Freedom.',font=font(30),fill=G)
def panel(path,xy,size,label,base=D):
 x,y=xy;w,h=size;im=Image.open(R/path).convert('RGBA');im.thumbnail((w,h),Image.Resampling.LANCZOS); tile=Image.new('RGBA',(w,h),base);tile.alpha_composite(im,((w-im.width)//2,(h-im.height)//2));sheet.paste(tile.convert('RGB'),(x,y));dr.text((x,y+h+9),label,font=font(21),fill=S)
panel('logos/heartbeat-orange-1024.png',(64,245),(480,300),'01 / Canonical flat mark','#1D2922');panel('signature/heartbeat-dimensional-1024.png',(660,245),(480,300),'02 / Sculpted expression','#1D2922');panel('logos/heartbeat-light-surface-1024.png',(1256,245),(480,300),'03 / Light surface',I)
panel('master/lockup-horizontal-dark-surface.png',(64,600),(810,135),'04 / Corporate lockup','#1D2922');panel('master/lockup-horizontal-light-surface.png',(926,600),(810,135),'05 / Light lockup',I)
panel('banners/x-header-1500x500.png',(64,798),(1080,360),'06 / X header');panel('avatars/avatar-flat-1024.png',(1210,798),(360,360),'07 / Official avatar')
for i,(n,c) in enumerate([('ORANGE',O),('CHARCOAL',D),('IVORY',I),('GREEN',G),('SAGE',S)]):
 x=64+i*340;dr.rounded_rectangle((x,1240,x+300,1330),radius=8,fill=c,outline='#41544A');dr.text((x,1345),n+'  '+c,font=font(20),fill=I)
sheet.save(R/'PREVIEW.jpg',quality=94)
# Banner crop contact sheet
B=Image.new('RGB',(1500,1850),D);bd=ImageDraw.Draw(B);bd.text((48,26),'CHANNEL ART / CROP REVIEW',font=font(32),fill=I)
for i,(name,label) in enumerate([('x-header-1500x500','X / 1500 x 500'),('youtube-banner-2560x1440','YouTube / 2560 x 1440'),('linkedin-company-cover-1512x256','LinkedIn / 1512 x 256'),('facebook-cover-1920x1080','Facebook / provisional crop'),('nostr-banner-1500x500','Nostr / provisional crop'),('open-graph-1200x630','Open Graph / 1200 x 630')]):
 x=48+(i%2)*720;y=95+(i//2)*575;im=Image.open(R/f'banners/{name}.png').convert('RGB');im.thumbnail((690,480));B.paste(im,(x,y));bd.text((x,y+im.height+12),label,font=font(22),fill=S)
B.save(R/'BANNER_PREVIEW.jpg',quality=94)
# manifest
files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='MANIFEST.sha256');put('MANIFEST.sha256',''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(R)}\n' for p in files))
print('files',len(files)+1)
