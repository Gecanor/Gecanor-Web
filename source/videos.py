# -*- coding: utf-8 -*-
"""Vídeo de LinkedIn (1080x1080, 14 s, sin audio) para cada artículo.

  python3 source/videos.py <slug>        → videos/<slug>.mp4 y videos/<slug>-miniatura.jpg
  python3 source/videos.py --all

Mismo estilo que las portadas (source/covers.py): portada animada → lista de
puntos clave con sello → cierre en negro con gecanor.com. Los textos salen de la
clave 'video' de cada artículo en source/articles/articles.py:

  'video': {'lines': [...título en líneas...], 'kicker': (izq, centro, dcha),
            'headline': ('Frase 1.', 'Frase 2.'), 'items': [(título, subtítulo, sello), ...],
            'end': ('La guía', 'completa,', 'paso a paso.')}

La miniatura (fotograma de la portada) se sube en LinkedIn como «Vista en
miniatura del vídeo», porque el primer fotograma está vacío.
"""
import html, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'articles'))
import covers
from articles import ARTICLES

OUT = HERE.parent / 'videos'
W = H = 1080
FPS = 30
DUR = 14.0
LOGO = re.sub(r'<\?xml[^>]*\?>', '', covers.LOGO)
CSS = covers.CSS.replace('var(--w)', f'{W}px').replace('var(--h)', f'{H}px') + """
.frame{inset:44px}.row{font-size:17px}
#title{flex:1;display:flex;flex-direction:column;justify-content:center;font-weight:800;font-stretch:62%;text-transform:uppercase;line-height:.95;font-size:var(--ts);letter-spacing:-.01em;padding-top:90px}
#title .ln{overflow:hidden;display:block}#title .ln span{display:inline-block}
.foot{font-size:17px}.foot svg{height:54px}
.badge{width:160px;height:160px;right:70px;top:104px}.badge b{font-size:40px}.badge i{font-size:12px}
.tag{right:70px;bottom:150px;font-size:15px}
#list{position:absolute;inset:44px;display:flex;flex-direction:column;opacity:0;background:#FBFBF9}
#list h2{font-weight:800;font-stretch:62%;text-transform:uppercase;font-size:84px;line-height:.95;margin:64px 0 44px}
#list h2 em{font-style:normal;color:#6F6E69}
.it{display:grid;grid-template-columns:70px 1fr auto;gap:0 16px;align-items:center;border-top:1.5px solid #0B0B0B;padding:var(--ip) 0;font-size:var(--if);font-weight:600;letter-spacing:-.01em}
.it:last-of-type{border-bottom:1.5px solid #0B0B0B}
.it .n{font-family:'M';font-size:18px;color:#6F6E69;font-weight:400}
.it small{display:block;font-family:'M';font-size:16px;font-weight:400;color:#6F6E69;letter-spacing:.04em;text-transform:uppercase;margin-top:6px}
.ok{justify-self:end;font-family:'M';font-size:19px;letter-spacing:.08em;border:2px solid #0B0B0B;padding:8px 14px;transform:rotate(-8deg);font-weight:500;white-space:nowrap;text-transform:uppercase}
#end{position:absolute;inset:0;background:#0B0B0B;color:#fff;opacity:0;display:flex;flex-direction:column;justify-content:space-between;padding:44px}
#end .r{display:flex;justify-content:space-between;font-family:'M';font-size:17px;letter-spacing:.06em;text-transform:uppercase;color:#8F8E89;border-top:2px solid #fff;padding-top:12px}
#end h3{font-weight:800;font-stretch:62%;text-transform:uppercase;font-size:120px;line-height:.94}
#end h3 em{font-style:normal;color:#8F8E89}
#end .cta{display:flex;justify-content:space-between;align-items:flex-end}
#end .btn{background:#fff;color:#0B0B0B;font-family:'M';font-size:22px;letter-spacing:.1em;text-transform:uppercase;padding:22px 30px}
#end svg{height:84px;width:auto}#end svg *{fill:#fff}
"""

JS = """
const E=t=>t<0?0:t>1?1:1-Math.pow(1-t,3);
const B=t=>{t=Math.min(Math.max(t,0),1);const c=1.70158;return 1+(c+1)*Math.pow(t-1,3)+c*Math.pow(t-1,2);};
const $=id=>document.getElementById(id);
function render(t){
  $('row').style.opacity=E(t/0.4); $('row').style.transform=`translateY(${(1-E(t/0.4))*-20}px)`;
  document.querySelectorAll('#title .ln span').forEach((s,i)=>{const p=E((t-0.25-i*0.16)/0.55);s.style.transform=`translateY(${(1-p)*110}%)`;});
  $('foot').style.opacity=E((t-0.9)/0.4);
  const b=B((t-1.0)/0.5); $('badge').style.transform=`scale(${b}) rotate(${-12+(1-Math.min(b,1))*-40+Math.max(0,t-1.5)*4}deg)`;
  const g=E((t-1.3)/0.45); $('tag').style.transform=`translateY(${(1-g)*-60}px) rotate(5deg)`; $('tag').style.opacity=g;
  const L=E((t-4.2)/0.35); $('list').style.opacity=L; $('list').style.transform=`translateY(${(1-L)*30}px)`;
  ['badge','tag'].forEach(id=>$(id).style.visibility=t>=4.4?'hidden':'visible');
  const its=document.querySelectorAll('.it'), step=Math.min(0.95,4.6/its.length);
  its.forEach((el,i)=>{
    const p=E((t-5.0-i*step)/0.4); el.style.opacity=p; el.style.transform=`translateX(${(1-p)*-40}px)`;
    const k=B((t-5.35-i*step)/0.35); const ok=el.querySelector('.ok'); ok.style.transform=`rotate(-8deg) scale(${Math.max(0,k)})`; ok.style.opacity=k>0?1:0;
  });
  const e=E((t-10.8)/0.45); $('end').style.opacity=e;
  $('end').querySelector('h3').style.transform=`translateY(${(1-E((t-11.0)/0.6))*40}px)`;
}
render(0);
"""


def number(slug):
    order = sorted(ARTICLES, key=lambda a: a['date'])
    return next(i for i, a in enumerate(order, 1) if a['slug'] == slug)


def page(a, lang='es'):
    v = a['video'][lang] if lang in a['video'] else a['video']
    e = html.escape
    R, READ, URL, BADGE = covers.TXT[lang]
    cat = covers.CAT[lang].get(a['cat'], a['cat'])
    n = number(a['slug'])
    lines = v['lines']
    ts = 122 if max(len(l) for l in lines) <= 18 else 104
    items = v['items']
    ip, isz = {3: (40, 48), 4: (34, 46), 5: (30, 44), 6: (22, 38), 7: (16, 34)}[len(items)]
    k1, k2, k3 = v['kicker']
    h1, h2 = v['headline']
    end = v.get('end', ('La guía', 'completa,', 'paso a paso.'))
    its = ''.join(f'<div class="it"><span class="n">{i:02d}</span><span>{e(t)}<small>{e(s)}</small></span><span class="ok">{e(ok)}</span></div>'
                  for i, (t, s, ok) in enumerate(items, 1))
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>:root{{--ts:{ts}px;--ip:{ip}px;--if:{isz}px}}{CSS}</style></head><body>
<div class="frame" id="cover">
  <div class="row" id="row"><span>Gecanor Beauty Tech</span><span>{R} · Nº {n:02d}</span><span>{cat}</span><span>{a['time']} {READ}</span></div>
  <div id="title">{''.join(f'<span class="ln"><span>{e(l)}</span></span>' for l in lines)}</div>
  <div class="foot" id="foot"><span>{URL}</span>{LOGO}</div>
</div>
<div class="badge" id="badge"><b>{BADGE}</b><i>VOL. 01</i></div>
<div class="tag" id="tag">Ref. GCN-R-{n:02d}<hr>Barcelona — Chengdu</div>
<div id="list">
  <div class="row"><span>{e(k1)}</span><span>{e(k2)}</span><span>{cat}</span><span>{e(k3)}</span></div>
  <h2>{e(h1)}<br><em>{e(h2)}</em></h2>
  {its}
</div>
<div id="end">
  <div class="r"><span>Gecanor Beauty Tech</span><span>Barcelona — Chengdu</span></div>
  <h3>{e(end[0])}<br>{e(end[1])}<br><em>{e(end[2])}</em></h3>
  <div class="cta"><span class="btn">{URL} ↗</span>{LOGO}</div>
</div>
<script>{JS}</script></body></html>"""


def make(a, lang='es'):
    from playwright.sync_api import sync_playwright
    OUT.mkdir(exist_ok=True)
    suffix = '' if lang == 'es' else f'-{lang}'
    out = OUT / f"{a['slug']}{suffix}.mp4"
    thumb = OUT / f"{a['slug']}{suffix}-miniatura.jpg"
    exe = os.environ.get('CHROME', '/usr/bin/google-chrome')
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe if os.path.exists(exe) else None, args=['--no-sandbox'])
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.set_content(page(a, lang))
        pg.wait_for_timeout(500)
        # el título no debe salirse del ancho
        over = pg.evaluate("[...document.querySelectorAll('#title .ln span')].some(s=>s.getBoundingClientRect().right>1036)")
        assert not over, f"{a['slug']}: una línea del título es demasiado larga"
        pg.evaluate('render(3.0)')
        pg.screenshot(path=str(thumb), type='jpeg', quality=90)
        tmp = str(out) + '.tmp.mp4'
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                               '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp],
                              stdin=subprocess.PIPE)
        for i in range(int(DUR * FPS)):
            pg.evaluate(f'render({i / FPS})')
            ff.stdin.write(pg.screenshot(type='jpeg', quality=92))
        ff.stdin.close()
        b.close()
        if ff.wait() != 0:
            raise RuntimeError('ffmpeg falló')
        os.replace(tmp, out)
    print('OK', out.relative_to(HERE.parent), '+', thumb.name)


if __name__ == '__main__':
    args = sys.argv[1:]
    todo = [a for a in ARTICLES if 'video' in a] if args == ['--all'] else [a for a in ARTICLES if a['slug'] in args]
    if not todo:
        sys.exit('Uso: python3 source/videos.py <slug> | --all  (el artículo necesita la clave "video")')
    for a in todo:
        make(a)
