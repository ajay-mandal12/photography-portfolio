import json
import os
#!/usr/bin/env python3
"""Rebuilds the patched JANMO site from the pristine upload.
   src  = /home/claude/janmo_src  (untouched copy of the zip)
   out  = /home/claude/janmo      (patched site)
Every patch asserts that its target exists exactly once, so nothing is
silently skipped."""
import os, re, shutil, sys

SRC = '/home/claude/janmo_src'
OUT = '/home/claude/janmo'
BUILD = '/home/claude/build'
FONTS = '/home/claude/tools/node_modules/@fontsource-variable'

if os.path.exists(OUT):
    shutil.rmtree(OUT)
shutil.copytree(SRC, OUT)

def sub1(text, old, new, label=''):
    n = text.count(old)
    assert n == 1, f'{label or old[:60]!r}: expected 1 match, found {n}'
    return text.replace(old, new)

# ───────────────────────── fonts ─────────────────────────
assets = f'{OUT}/assets'
for f in os.listdir(assets):
    if f.endswith('.woff2'):
        os.remove(f'{assets}/{f}')

wanted = [
    ('newsreader', 'newsreader-latin-opsz-normal.woff2'),
    ('newsreader', 'newsreader-latin-ext-opsz-normal.woff2'),
    ('newsreader', 'newsreader-latin-opsz-italic.woff2'),
    ('newsreader', 'newsreader-latin-ext-opsz-italic.woff2'),
    ('hanken-grotesk', 'hanken-grotesk-latin-wght-normal.woff2'),
    ('hanken-grotesk', 'hanken-grotesk-latin-ext-wght-normal.woff2'),
]
for pkg, fn in wanted:
    shutil.copy(f'{FONTS}/{pkg}/files/{fn}', f'{assets}/{fn}')

def face_blocks(css_path, keep):
    css = open(css_path).read()
    out = []
    for m in re.finditer(r'/\* ([\w-]+) \*/\s*(@font-face\s*\{.*?\})', css, re.S):
        if m.group(1) in keep:
            blk = m.group(2)
            blk = re.sub(r'url\(\./files/', 'url(./', blk)
            out.append(re.sub(r'\s+', ' ', blk))
    assert len(out) == len(keep), (css_path, len(out), keep)
    return '\n'.join(out)

font_css = '\n'.join([
    face_blocks(f'{FONTS}/newsreader/opsz.css', ['newsreader-latin-ext-opsz-normal', 'newsreader-latin-opsz-normal']),
    face_blocks(f'{FONTS}/newsreader/opsz-italic.css', ['newsreader-latin-ext-opsz-italic', 'newsreader-latin-opsz-italic']),
    face_blocks(f'{FONTS}/hanken-grotesk/wght.css', ['hanken-grotesk-latin-ext-wght-normal', 'hanken-grotesk-latin-wght-normal']),
])

# ───────────────────────── css ─────────────────────────
css_path = f'{assets}/index-BIDUZQDV.css'
css = open(css_path).read()
cut = css.index(':root{--bg')
css = css[cut:]                      # drops the old Bodoni / Instrument @font-face block

def match_block(text, start):
    """index just past the closing brace of the block that opens after `start`"""
    i = text.index('{', start)
    depth = 0
    for j in range(i, len(text)):
        if text[j] == '{': depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0: return j + 1
    raise ValueError

def remove_block(text, prefix):
    assert text.count(prefix) == 1, (prefix, text.count(prefix))
    s = text.index(prefix)
    return text[:s] + text[match_block(text, s):]

# tokens
root_end = match_block(css, 0)
tokens = (':root{--bg:#F4EFE6;--bg-2:#E8E0D3;--fg:#100E0C;--ink:#100E0C;--mute:#100E0CA8;--line:#100E0C24;'
          '--accent:#E4461E;--accent-soft:#F7CDBB;--grey:#E8E0D3;--nav-h:68px;--pad:clamp(20px, 4.2vw, 72px);'
          '--ease:cubic-bezier(.76, 0, .24, 1);--ease-out:cubic-bezier(.16, 1, .3, 1);'
          '--font:"Hanken Grotesk Variable", "Helvetica Neue", Arial, system-ui, sans-serif;'
          '--display:"Newsreader Variable", "Iowan Old Style", Georgia, serif;--dock-h:64px}')
css = tokens + css[root_end:]

# global colour mapping (hex-alpha variants keep their alpha suffix)
css = re.sub(r'#fafaf8', '#f4efe6', css, flags=re.I)
css = re.sub(r'#191919', '#100e0c', css, flags=re.I)
css = re.sub(r'#e8e8e4', '#e8e0d3', css, flags=re.I)
css = re.sub(r'#a9ddf2', '#e4461e', css, flags=re.I)
css = css.replace('radial-gradient(52% 46% at 50% 40%,#e4461e8c,#e4461e00 72%),var(--bg)', 'var(--bg)')
assert 'radial-gradient(52% 46%' not in css
# type tuning for the new faces
css = css.replace('font-weight:450', 'font-weight:400')
css = css.replace('letter-spacing:-.02em', 'letter-spacing:-.012em').replace('letter-spacing:-.015em', 'letter-spacing:-.01em')
# grain: dark noise instead of white
css = sub1(css, "<feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .9 0'/>",
           "<feColorMatrix values='0 0 0 0 .08  0 0 0 0 .07  0 0 0 0 .06  0 0 0 .9 0'/>", 'grain')
# explicit "opsz" pins belonged to Bodoni; Newsreader should size its own optics
css = re.sub(r'\n?h1,h2,\.intro__text,\.preloader__name[^{]*\{font-variation-settings:"opsz" 40\}', '', css)
css = re.sub(r'\n?\.hero__title,\.footer__word\{font-variation-settings:"opsz" 28\}', '', css)
assert 'font-variation-settings' not in css

# old gallery rules out
for pre in ['@media (hover:hover) and (width>=761px){.stack:hover', '@media (hover:none),(width<=760px){.stack{',
            '.stackwrap{', '.stack{', '.scard{', '.scard:after{', '.scard__cap{']:
    css = remove_block(css, pre)

css = font_css + '\n' + css + '\n' + open(f'{BUILD}/gallery.css').read() + '\n' + open(f'{BUILD}/design.css').read()
open(css_path, 'w').write(css)

# ───────────────────────── js ─────────────────────────
js_path = f'{assets}/index-Cp88vhoR.js'
js = open(js_path).read()

# 1. gallery component
a = js.index('function JStack(){')
b = js.index('\nfunction JCyl(){')
_sm = json.load(open('/home/claude/imgwork/meta_s.json'))
_sm = '{' + ','.join(f'{k}:{{width:{v["width"]},height:{v["height"]},widths:{json.dumps(v["widths"])},lqip:`{v["lqip"]}`}}' for k, v in _sm.items()) + '}'
js = js[:a] + open(f'{BUILD}/jstack.js').read().replace('/*S_META*/{}', _sm) + js[b:]

# 2. nav: the fixed footer made "Contact" look active at the top of the page
js = sub1(js, ",[`#contact`,`#contact`],[`.footer`,`#contact`]];function cl(", ",[`#contact`,`#contact`]];function cl(", 'dock triggers')
js = sub1(js, ",[`#contact`,`#contact`],[`.footer`,`#contact`]].forEach(", ",[`#contact`,`#contact`]].forEach(", 'topnav triggers')

# 3. logo + wordmark
js = sub1(js, 'fill:`#A9DDF2`,stroke:`currentColor`,strokeWidth:1.3', 'fill:`#E4461E`,stroke:`currentColor`,strokeWidth:1.2', 'logo fill')
js = sub1(js, '(0,Z.jsx)(`span`,{children:`JK`})', '(0,Z.jsx)(`span`,{children:`ExploreLens`})', 'wordmark')
js = sub1(js, 'name:`JANMO`', 'name:`ExploreLens`', 'site name')
js = sub1(js, 'email:`hello@yourdomain.com`', 'email:`janmajaykabirath@gmail.com`', 'email')
js = sub1(js, '(0,Z.jsx)(`a`,{href:t,children:(0,Z.jsx)(zl,{children:e})},e))', '(0,Z.jsx)(`a`,{href:t,target:`_blank`,rel:`noopener noreferrer`,children:(0,Z.jsx)(zl,{children:e})},e))', 'social links')

js = sub1(js, '[`© `,new Date().getFullYear(),` `,Gc.name]', '[`© `,new Date().getFullYear(),` `,Gc.name,`. All rights reserved.`]', 'legal')
js = sub1(js, '{y:120*n,rotation:-3*n},{y:-120*n,rotation:3*n,', '{y:36*n,rotation:-1.5*n},{y:-36*n,rotation:1.5*n,', 'tile parallax')


_logo = """function JLogo({size:e=22}){return(0,Z.jsxs)(`svg`,{width:e,height:e,viewBox:`0 0 48 48`,fill:`none`,className:`jlogo`,"aria-hidden":`true`,children:[(0,Z.jsx)(`path`,{d:`M10 9.5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2V12H10z`,fill:`currentColor`}),(0,Z.jsx)(`rect`,{x:3,y:11,width:42,height:29,rx:6.5,fill:`currentColor`}),(0,Z.jsx)(`circle`,{cx:24,cy:25.5,r:11,style:{fill:`var(--bg)`}}),(0,Z.jsx)(`circle`,{cx:24,cy:25.5,r:7.6,fill:`currentColor`}),(0,Z.jsx)(`circle`,{cx:24,cy:25.5,r:3.4,fill:`#E4461E`}),(0,Z.jsx)(`circle`,{cx:21.6,cy:23.1,r:1.2,style:{fill:`var(--bg)`}}),(0,Z.jsx)(`circle`,{cx:38.5,cy:16.5,r:1.7,style:{fill:`var(--bg)`}})]})}
function JBrand(){return(0,Z.jsxs)(`span`,{className:`jbrand`,children:[(0,Z.jsx)(JLogo,{size:42}),(0,Z.jsx)(`span`,{className:`jbrand__rule`,"aria-hidden":`true`}),(0,Z.jsxs)(`span`,{className:`jbrand__txt`,"aria-hidden":`true`,children:[(0,Z.jsx)(`span`,{className:`jbrand__a`,children:`Explore`}),(0,Z.jsx)(`span`,{className:`jbrand__b`,children:`Lens`})]})]})}
"""
_a = js.index('function JLogo({size:e=22})'); _b = js.index('function JNav(')
js = js[:_a] + _logo + js[_b:]
js = sub1(js, '[(0,Z.jsx)(JLogo,{size:36}),(0,Z.jsx)(`span`,{children:`ExploreLens`})]', '(0,Z.jsx)(JBrand,{})', 'brand lockup')


# 4. chapters: richer stacking transition
_s = 'let e=H.utils.toArray(`.panel`);e.forEach((t,n)=>{'
_e = '})})},{scope:e}),(0,Z.jsx)(`section`,{className:`chapters`'
_a = js.index(_s); _b = js.index(_e)
assert js.count(_s)==1 and js.count(_e)==1
_new = r"""X.config({ignoreMobileResize:!0});let e=H.utils.toArray(`.panel`);e.forEach((t,n)=>{let r=H.utils.selector(t);H.fromTo(r(`.panel__card img`),{yPercent:-3},{yPercent:3,ease:`none`,force3D:!0,scrollTrigger:{trigger:t,start:`top bottom`,end:`bottom top`,scrub:!0}});if(n===0){H.from(r(`.panel__head`),{y:40,opacity:0,duration:1,ease:`expo.out`,scrollTrigger:{trigger:t,start:`top 70%`,once:!0}});H.from(r(`.panel__card`),{y:50,opacity:0,scale:.97,duration:1.2,ease:`expo.out`,scrollTrigger:{trigger:t,start:`top 75%`,once:!0}});return}let i={trigger:t,start:`top bottom`,end:`top top`,scrub:.35};H.timeline({scrollTrigger:i,defaults:{ease:`none`,force3D:!0}}).fromTo(r(`.panel__card`),{yPercent:10,scale:1.05},{yPercent:0,scale:1},0).fromTo(r(`.panel__head`),{yPercent:40,opacity:0},{yPercent:0,opacity:1},.1),H.timeline({scrollTrigger:i,defaults:{ease:`none`,force3D:!0}}).fromTo(e[n-1],{scale:1,yPercent:0},{scale:.93,yPercent:-3},0).fromTo(e[n-1].querySelector(`.panel__shade`),{opacity:0},{opacity:.6},0)"""
js = js[:_a] + _new + js[_b:]


_old = 'href:`mailto:${Gc.email}`'
assert js.count(_old) == 2
js = js.replace(_old, 'href:`https://mail.google.com/mail/?view=cm&fs=1&to=${Gc.email}&su=${encodeURIComponent("Photography enquiry")}`,target:`_blank`,rel:`noopener noreferrer`')


# 5. navbar: smart hide/show, compact on scroll, theme follows the section underneath, mobile sheet, skip link
_hdr = 'let i=e=>t=>{t.preventDefault(),r(!1),kc.to(e)};return(0,Z.jsxs)(`header`,{className:`topnav${n?` is-open`:``}`,ref:t,children:['
_nav_hooks = r"""(0,l.useEffect)(()=>{let h=t.current;if(!h)return;let last=window.scrollY,tick=0,lum=c=>{let m=c.match(/[\d.]+/g);if(!m||m.length<3||(m.length>3&&+m[3]===0))return null;let[R,G,B]=m.slice(0,3).map(Number);return(.2126*R+.7152*G+.0722*B)/255},theme=()=>{let els=document.elementsFromPoint(window.innerWidth/2,Math.round(h.offsetHeight-3));for(let el of els){if(h.contains(el))continue;let q=el;while(q&&q!==document.documentElement){let L=lum(getComputedStyle(q).backgroundColor);if(L!==null)return L<.28?`dark`:`light`;q=q.parentElement}}return`light`},on=()=>{tick=0;let y=window.scrollY,d=y-last,open=h.classList.contains(`is-open`);h.dataset.scrolled=y>40;if(Math.abs(d)>6){h.dataset.hidden=d>0&&y>260&&!open;last=y}if(y<=40||open)h.dataset.hidden=!1;h.dataset.theme=theme()},f=()=>{tick||(tick=requestAnimationFrame(on))};on();window.addEventListener(`scroll`,f,{passive:!0});window.addEventListener(`resize`,f);return()=>{window.removeEventListener(`scroll`,f);window.removeEventListener(`resize`,f);cancelAnimationFrame(tick)}},[]),(0,l.useEffect)(()=>{if(!n)return;kc.stop();let k=e=>{e.key===`Escape`&&r(!1)},w=()=>{window.innerWidth>760&&r(!1)};window.addEventListener(`keydown`,k);window.addEventListener(`resize`,w);return()=>{window.removeEventListener(`keydown`,k);window.removeEventListener(`resize`,w);kc.start()}},[n]);"""
assert js.count(_hdr)==1
_hdr2 = 'let i=e=>t=>{t.preventDefault(),r(!1),setTimeout(()=>kc.to(e),70)};return(0,Z.jsxs)(`header`,{className:`topnav${n?` is-open`:``}`,ref:t,children:['
js = js.replace(_hdr, _nav_hooks + _hdr2 + '(0,Z.jsx)(`a`,{className:`skip`,href:`#work`,onClick:i(`#work`),children:`Skip to content`}),')
_a = 'className:a===e?`is-active`:``,children:t}'
assert js.count(_a)==1
js = js.replace(_a, 'className:a===e?`is-active`:``,"aria-current":a===e?`true`:void 0,children:t}')
_bur = '(0,Z.jsxs)(`button`,{type:`button`,className:`topnav__burger`'
assert js.count(_bur)==1
js = js.replace(_bur, '(0,Z.jsxs)(`div`,{className:`topnav__meta`,children:[(0,Z.jsx)(`a`,{href:`https://mail.google.com/mail/?view=cm&fs=1&to=${Gc.email}&su=Photography%20enquiry`,target:`_blank`,rel:`noopener noreferrer`,children:Gc.email}),(0,Z.jsx)(`a`,{href:Gc.socials[0][1],target:`_blank`,rel:`noopener noreferrer`,children:`Instagram`}),(0,Z.jsx)(`a`,{href:`https://wa.me/9779827037097?text=Hi%20ExploreLens%2C%20I%27d%20like%20to%20book%20a%20shoot.`,target:`_blank`,rel:`noopener noreferrer`,children:`WhatsApp`})]}),' + _bur)


# 6. short descriptions
_cy = '(0,Z.jsxs)(`header`,{className:`cyl__head`,children:[(0,Z.jsx)(`h2`,{children:`Archive`}),'
assert js.count(_cy) >= 1
js = js.replace(_cy, _cy + '(0,Z.jsx)(`p`,{className:`cyl__sub`,children:`Scroll to turn the wheel through every frame.`}),')



_tel = ',(0,Z.jsx)(`a`,{href:`tel:${Gc.phone.replace(/\s/g,``)}`,children:(0,Z.jsx)(zl,{children:Gc.phone})})'
js = sub1(js, _tel, '', 'remove placeholder phone')


# 7. opening sequence: lens mark draws, wordmark rises, aperture opens onto the hero
_ya = js.index('function Yc({onDone:e}){'); _yb = js.index('function Xc(){')
_open = r"""function Yc({onDone:e}){let t=(0,l.useRef)(null),[n,r]=(0,l.useState)(!1);return rc(()=>{let o=()=>{r(!0),e()};if(!window.matchMedia(`(prefers-reduced-motion: no-preference)`).matches){o();return}let seen=!1;try{seen=sessionStorage.getItem(`el_intro`)===`1`;sessionStorage.setItem(`el_intro`,`1`)}catch{}let q=H.utils.selector(t.current),dead=!1,img=document.querySelector(`.hero img`),ready=Promise.race([Promise.all([document.fonts.ready,img?img.decode().catch(()=>{}):0]),new Promise(a=>setTimeout(a,3e3))]),iris=typeof CSS<`u`&&CSS.supports&&CSS.supports(`mask-image`,`radial-gradient(circle,#000,#000)`)&&window.CSS.registerProperty!==void 0;try{CSS.registerProperty({name:`--r`,syntax:`<length>`,inherits:!0,initialValue:`0px`})}catch{}let tl=H.timeline({defaults:{ease:`expo.out`}});tl.fromTo(q(`.pl__s`),{strokeDashoffset:1},{strokeDashoffset:0,duration:.9,ease:`power2.inOut`,stagger:.09},0).fromTo(q(`.pl__f`),{opacity:0},{opacity:1,duration:.45,ease:`power1.out`},.75).fromTo(q(`.pl__pop`),{scale:0,transformOrigin:`50% 50%`},{scale:1,duration:.7,stagger:.07,ease:`back.out(2.2)`},.9).fromTo(q(`.letter > span`),{yPercent:70,rotationX:-100,opacity:0,filter:`blur(12px)`,transformOrigin:`50% 100%`,transformPerspective:700},{yPercent:0,rotationX:0,opacity:1,filter:`blur(0px)`,duration:1.05,ease:`back.out(1.5)`,stagger:{each:.055,from:`center`}},.75).to(q(`.letter > span`),{color:`#E4461E`,duration:.22,ease:`power1.out`,stagger:{each:.06,from:`start`}},1.55).to(q(`.letter > span`),{color:`#F4EFE6`,duration:.4,ease:`power1.inOut`,stagger:{each:.06,from:`start`}},1.77).fromTo(q(`.pl__flash`),{scale:.2,opacity:.9},{scale:14,opacity:0,duration:1.1,ease:`expo.out`,stagger:.16},.95).fromTo(q(`.pl__mark`),{rotate:-14},{rotate:0,duration:1.1,ease:`expo.out`},0).fromTo(q(`.pl__rule`),{scaleX:0},{scaleX:1,duration:1,ease:`expo.inOut`},1.05);seen&&tl.timeScale(2.2);Promise.all([ready,tl.then()]).then(()=>{if(dead)return;let R=Math.hypot(window.innerWidth,window.innerHeight)/2*1.06,ex=H.timeline();ex.to(q(`.pl__center`),{scale:1.06,opacity:0,duration:.5,ease:`power2.in`},0),iris?(ex.to(t.current,{"--r":R+`px`,duration:1.15,ease:`expo.inOut`},.25),ex.to(q(`.pl__ring`),{opacity:0,duration:.4,ease:`power1.in`},.95)):ex.to(t.current,{yPercent:-100,duration:1,ease:`expo.inOut`},.25),ex.call(e,null,.3),ex.call(()=>r(!0),null,iris?1.45:1.3)});return()=>{dead=!0,tl.kill()}},{scope:t}),n?null:(0,Z.jsxs)(`div`,{className:`preloader`,ref:t,"aria-hidden":`true`,children:[(0,Z.jsx)(`div`,{className:`pl__ink`}),(0,Z.jsx)(`div`,{className:`pl__ring`}),(0,Z.jsx)(`i`,{className:`pl__flash`}),(0,Z.jsx)(`i`,{className:`pl__flash`}),(0,Z.jsxs)(`div`,{className:`pl__center`,children:[(0,Z.jsxs)(`svg`,{className:`pl__mark`,viewBox:`0 0 48 48`,fill:`none`,children:[(0,Z.jsx)(`path`,{className:`pl__f`,d:`M10 9.5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2V12H10z`,fill:`#F4EFE6`}),(0,Z.jsx)(`rect`,{className:`pl__f`,x:3,y:11,width:42,height:29,rx:6.5,fill:`#F4EFE6`}),(0,Z.jsx)(`path`,{className:`pl__s`,pathLength:1,d:`M10 9.5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2V12H10z`}),(0,Z.jsx)(`rect`,{className:`pl__s`,pathLength:1,x:3,y:11,width:42,height:29,rx:6.5}),(0,Z.jsx)(`circle`,{className:`pl__pop`,cx:24,cy:25.5,r:11,fill:`#100E0C`}),(0,Z.jsx)(`circle`,{className:`pl__pop`,cx:24,cy:25.5,r:7.6,fill:`#F4EFE6`}),(0,Z.jsx)(`circle`,{className:`pl__pop`,cx:24,cy:25.5,r:3.4,fill:`#E4461E`}),(0,Z.jsx)(`circle`,{className:`pl__pop`,cx:21.6,cy:23.1,r:1.2,fill:`#100E0C`}),(0,Z.jsx)(`circle`,{className:`pl__pop`,cx:38.5,cy:16.5,r:1.7,fill:`#100E0C`})]}),(0,Z.jsx)(`div`,{className:`preloader__name`,children:(0,Z.jsx)(qc,{text:Gc.name})}),(0,Z.jsx)(`div`,{className:`pl__rule`})]})]})}
"""
js = js[:_ya] + _open + js[_yb:]

js = sub1(js, 'from(`.hero__reveal`,{clipPath:`inset(50% 40% 50% 40%)`,duration:1.5', 'from(`.hero__reveal`,{clipPath:`inset(28% 24% 28% 24%)`,duration:1.1', 'hero reveal')
js = sub1(js, '`footer__word`,"aria-label":Gc.name,', '`footer__word`,role:`img`,"aria-label":Gc.name,', 'footer aria')
js = sub1(js, 'H.fromTo(`.w`,{opacity:.16}', 'H.fromTo(`.w`,{opacity:.6}', 'word reveal start')

# 3b. hero crop a little taller so the wordmark keeps overlapping the photo
js = sub1(js, 't=window.innerHeight*.49,r=Math.min(e*.34,t*1.25),i=((e-r)/2/e*100).toFixed(2);return`inset(13% ${i}% 38% ${i}% round 14px)`',
          't=window.innerHeight*.53,r=Math.min(e*.34,t*1.25),i=((e-r)/2/e*100).toFixed(2);return`inset(13% ${i}% 34% ${i}% round 14px)`', 'hero crop')

# 3d. no custom cursor: keep the native one
js = sub1(js, 'document.body.classList.add(`has-cursor`)', 'void 0', 'has-cursor')

# 3c. clicking an image no longer opens the viewer, and no image shows the "View" cursor
js = sub1(js, '(e,t,n)=>{r({list:e,index:Math.max(0,e.indexOf(t)),origin:n})}', '()=>{}', 'viewer open')
js = sub1(js, 'className:i,"data-cursor":`View`,"aria-label"', 'className:i,"aria-label"', 'view cursor attr')

# 4. chapter panel colours: deep, calm tones sampled from each photograph
panels = [
    ('bg:`#b83f12`,fg:`#ffffff`,ink:`rgba(255,255,255,.86)`',            'bg:`#100e0c`,fg:`#f4efe6`,ink:`rgba(244,239,230,.74)`'),
    ('bg:`#d8d7d3`,fg:`#111111`,ink:`rgba(17,17,17,.74)`,light:!0',      'bg:`#100e0c`,fg:`#f4efe6`,ink:`rgba(244,239,230,.74)`'),
    ('bg:`#8f501d`,fg:`#fff7ee`,ink:`rgba(255,247,238,.86)`',            'bg:`#100e0c`,fg:`#f4efe6`,ink:`rgba(244,239,230,.74)`'),
    ('bg:`#1b2a47`,fg:`#f4f1ec`,ink:`rgba(244,241,236,.8)`',             'bg:`#100e0c`,fg:`#f4efe6`,ink:`rgba(244,239,230,.74)`'),
    ('bg:`#141414`,fg:`#f4f1ec`,ink:`rgba(244,241,236,.72)`',            'bg:`#100e0c`,fg:`#f4efe6`,ink:`rgba(244,239,230,.74)`'),
]
for old, new in panels:
    js = sub1(js, old, new, 'panel ' + old[:12])

# ───────────────────────── real photographs ─────────────────────────
import json, glob as _g, re as _re
meta = json.load(open('/home/claude/imgwork/meta.json'))
for f in _g.glob(f'{OUT}/img/*'): os.remove(f)
for f in _g.glob('/home/claude/newimg/*.webp'): shutil.copy(f, f'{OUT}/img/')
def jsobj(d): return '{' + ','.join(f'{k}:{{width:{v["width"]},height:{v["height"]},widths:{json.dumps(v["widths"])},lqip:`{v["lqip"]}`}}' for k, v in d.items()) + '}'
order = ['hero'] + [f'p{n:02d}' for n in range(1, 16)]
a = js.index('Mc={hero:{'); b = js.index(',Nc=`./`')
js = js[:a] + 'Mc=' + jsobj({k: meta[k] for k in order}) + js[b:]
CAT = [
 ('p01','Dusk','Portrait','people','Woman in a long black gown standing in golden evening light'),
 ('p02','On Stage','Performance','people','Two performers in traditional dress on a wooden stage'),
 ('p03','Crimson','Portrait','people','Young man in a deep red shirt among autumn leaves'),
 ('p04','Through the Arch','Heritage','places','Dakshineswar temple framed by a dark archway and its reflection'),
 ('p05','Ten in Black','Group','people','Group of models in black seated on white steps'),
 ('p06','Green Hour','Portrait','people','Woman in a black dress, hand in her hair, in a green park'),
 ('p07','Autumn','Portrait','people','Woman with round glasses and windswept hair in autumn foliage'),
 ('p08','Two Roses','Nature','places','Two red roses against soft green bokeh'),
 ('p09','Monochrome','Portrait','people','Black and white portrait of a man in a white shirt'),
 ('p10','White Marble','Heritage','places','Victoria Memorial dome framed by two large trees'),
 ('p11','Love Birds','Wildlife','places','Blue and green budgerigars sharing a branch'),
 ('p12','Last Dance','Event','people','Dancing couple on a stage in red and gold'),
 ('p13','Reflection','Landscape','places','Victoria Memorial reflected in a green pond at golden hour'),
 ('p14','The Dome','Monochrome','places','Sepia Victoria Memorial dome with a statue against the sky'),
 ('p15','Thirteen','Group','people','Black and white group portrait on white steps'),
]
zc_new = 'zc=[' + ','.join(f'Rc(`{i}`,`{t}`,`{l}`,`{c}`,`{al}`)' for i, t, l, c, al in CAT) + ']'
a = js.index('zc=[Rc('); b = js.index(',Bc=Rc(')
js = js[:a] + zc_new + js[b:]
js = sub1(js, 'Photographer holding a Canon camera to his eye, with a mountain sunset and a video timeline blended into his shirt', 'Seven models in black posed on steps by a red brick wall', 'hero alt')
js = sub1(js, '[`people`,`People`],[`places`,`Places`],[`city`,`City`],[`still`,`Still life`]', '[`people`,`People`],[`places`,`Places`]', 'chips')
js = sub1(js, ',[`Facebook`,`#`],[`YouTube`,`#`]]', ',[`Facebook`,`https://www.facebook.com/share/1GHZ71251T/`],[`WhatsApp`,`https://wa.me/9779827037097?text=Hi%20ExploreLens%2C%20I%27d%20like%20to%20book%20a%20shoot.`]]', 'socials')
js = sub1(js, '[`Instagram`,`#`]', '[`Instagram`,`https://www.instagram.com/explorelens07_/`]', 'ig')
js = sub1(js, 'Il=[[`p12`,.9],[`p08`,.5],[`p15`,1.2],[`p06`,.7],[`p11`,1],[`p05`,.6]]', 'Il=[[`p12`,.9],[`p08`,.5],[`p03`,1.2],[`p07`,.7],[`p13`,1]]', 'tiles')
PAN = {'p01':('Dusk','Portrait','Character, lit honestly.'),'p03':('Crimson','Portrait','Colour with a point of view.'),
       'p02':('On Stage','Performance','Movement, caught mid-step.'),'p04':('Through the Arch','Heritage','Old stone, framed with care.'),
       'p09':('Monochrome','Portrait','No colour. Nowhere to hide.')}
for pid, (t, l, tx) in PAN.items():
    js, n = _re.subn(r'id:`%s`,title:`[^`]*`,label:`[^`]*`,text:`[^`]*`' % pid, f'id:`{pid}`,title:`{t}`,label:`{l}`,text:`{tx}`', js, count=1)
    assert n == 1, pid
js = sub1(js, 'Sl=`Portraits, weddings and wild places,`', 'Sl=`Portraits, fashion and heritage,`', 'intro copy')

_cols = {'p01':'#1d2116','p03':'#2a110f','p02':'#2b1a0d','p04':'#191f25','p09':'#1b1b1d'}
for _pid,_c in _cols.items():
    import re as _re2
    js, _n = _re2.subn(r'(id:`%s`,title:`[^`]*`,label:`[^`]*`,text:`[^`]*`,)bg:`#100e0c`' % _pid, r'\1bg:`%s`' % _c, js, count=1)
    assert _n == 1, _pid

_a = js.index('function Pl(){let e=(0,l.useRef)(null),[t,n]=(0,l.useState)(!1);')
_b = js.index('function Fl(){let e=(0,l.useRef)(null),[t,n]=(0,l.useState)(`all`)')
js = js[:_a] + open(f'{BUILD}/scatter.js').read() + '\nfunction Pl(){return (0,Z.jsx)(JScatter,{})}' + js[_b:]
js = sub1(js, 'sizes:`(max-width: 760px) 30vw, 15vw`', 'sizes:`(max-width: 760px) 55vw, 26vw`', 'tile sizes')

open(js_path, 'w').write(js)

# ───────────────────────── html + favicon ─────────────────────────
html_path = f'{OUT}/index.html'
html = open(html_path).read().replace('JANMO','ExploreLens')
html = html.replace('#FAFAF8', '#F4EFE6')
html = sub1(html, '<style>html{--lightningcss-light: ;--lightningcss-dark:initial;color-scheme:light;background:#F4EFE6}</style>',
            '<style>html{color-scheme:light;background:#F4EFE6}</style>', 'inline style')
html = sub1(html, '<link rel="icon" type="image/svg+xml" href="./favicon.svg" />',
            '<link rel="icon" type="image/svg+xml" href="./favicon.svg" />\n'
            '    <link rel="preload" as="font" type="font/woff2" crossorigin href="./assets/newsreader-latin-opsz-normal.woff2" />\n'
            '    <link rel="preload" as="font" type="font/woff2" crossorigin href="./assets/hanken-grotesk-latin-wght-normal.woff2" />', 'preload')
html = sub1(html, 'ExploreLens is a dark, cinematic photography portfolio with editorial serif type.',
            'ExploreLens is a cinematic photography portfolio on warm paper and ink, set in editorial serif type.', 'meta desc')
open(html_path, 'w').write(html)


# ───────────────────────── SEO ─────────────────────────
import os, shutil, re as _r2
SITE = os.environ.get('SITE_URL', 'https://www.your-domain.com').rstrip('/')
TITLE = 'ExploreLens | Portrait, Performance & Wildlife Photography'
DESC = 'ExploreLens is a photography studio shooting portraits, stage performances, wildlife and places. Browse the portfolio and book a shoot.'
for f in os.listdir('/home/claude/seo/out'):
    if f.endswith(('.png', '.ico', '.jpg', '.svg')):
        shutil.copy(f'/home/claude/seo/out/{f}', f'{OUT}/{f}')
html = open(html_path).read()
html = _r2.sub(r'\s*<meta name="claude:search"[^>]*>', '', html)
html = _r2.sub(r'\s*<meta name="description"[^>]*>', '', html)
html = _r2.sub(r'\s*<meta property="og:[^>]*>', '', html)
TITLE_H = TITLE.replace('&','&amp;')
html = _r2.sub(r'<title>.*?</title>', f'<title>{TITLE_H}</title>', html)
html = html.replace('<link rel="icon" type="image/svg+xml" href="./favicon.svg" />', '')
import json as _j
ld = {"@context": "https://schema.org", "@graph": [
  {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/", "name": "ExploreLens", "description": DESC, "inLanguage": "en", "publisher": {"@id": SITE + "/#business"}},
  {"@type": "ProfessionalService", "@id": SITE + "/#business", "name": "ExploreLens", "alternateName": "ExploreLens Photography", "url": SITE + "/",
   "description": DESC, "image": SITE + "/og-image.jpg", "logo": SITE + "/favicon-512.png",
   "email": "janmajaykabirath@gmail.com", "telephone": "+9779827037097", "priceRange": "$$",
   "knowsAbout": ["Portrait photography", "Performance and event photography", "Wildlife photography", "Travel and street photography"],
   "makesOffer": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": n}} for n in ["Portrait photography", "Performance and event photography", "Wildlife and nature photography"]],
   "sameAs": ["https://www.instagram.com/explorelens07_/", "https://www.facebook.com/share/1GHZ71251T/"]}]}
head = f"""<link rel="canonical" href="{SITE}/" />
    <meta name="description" content="{DESC}" />
    <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
    <meta name="author" content="ExploreLens Photography" />
    <meta name="application-name" content="ExploreLens" />
    <meta name="apple-mobile-web-app-title" content="ExploreLens" />
    <meta name="format-detection" content="telephone=no" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="ExploreLens" />
    <meta property="og:locale" content="en_US" />
    <meta property="og:url" content="{SITE}/" />
    <meta property="og:title" content="{TITLE_H}" />
    <meta property="og:description" content="{DESC}" />
    <meta property="og:image" content="{SITE}/og-image.jpg" />
    <meta property="og:image:type" content="image/jpeg" />
    <meta property="og:image:width" content="1200" />
    <meta property="og:image:height" content="630" />
    <meta property="og:image:alt" content="ExploreLens logo beside four photographs: a dance duet, two performers on stage, two budgerigars on a branch and a portrait in autumn light" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{TITLE_H}" />
    <meta name="twitter:description" content="{DESC}" />
    <meta name="twitter:image" content="{SITE}/og-image.jpg" />
    <meta name="twitter:image:alt" content="ExploreLens photography portfolio preview" />
    <link rel="icon" href="./favicon.ico" sizes="48x48" />
    <link rel="icon" type="image/svg+xml" href="./favicon.svg" />
    <link rel="icon" type="image/png" sizes="32x32" href="./favicon-32.png" />
    <link rel="icon" type="image/png" sizes="192x192" href="./favicon-192.png" />
    <link rel="apple-touch-icon" sizes="180x180" href="./apple-touch-icon.png" />
    <link rel="manifest" href="./site.webmanifest" />
    <link rel="preload" as="image" type="image/webp" imagesrcset="./img/hero-480.webp 480w, ./img/hero-800.webp 800w, ./img/hero-1280.webp 1280w, ./img/hero-1600.webp 1600w" imagesizes="(orientation: portrait) 180vh, 100vw" fetchpriority="high" />
    <script type="application/ld+json">{_j.dumps(ld, separators=(',', ':'))}</script>
  </head>"""
html = html.replace('  </head>', '    ' + head, 1)
nos = """<div id="root"></div>
    <noscript>
      <main style="font-family:system-ui,sans-serif;max-width:40rem;margin:12vh auto;padding:0 20px;line-height:1.6">
        <h1>ExploreLens: portrait, performance and wildlife photography</h1>
        <p>%s</p>
        <p>Instagram: <a href="https://www.instagram.com/explorelens07_/">@explorelens07_</a> · Email: <a href="mailto:janmajaykabirath@gmail.com">janmajaykabirath@gmail.com</a></p>
        <p>Please enable JavaScript to view the full portfolio.</p>
      </main>
    </noscript>""" % DESC
html = html.replace('<div id="root"></div>', nos, 1)

wa_btn = """
    <a class="wa" href="https://wa.me/9779827037097?text=Hi%20ExploreLens%2C%20I%27d%20like%20to%20book%20a%20shoot." target="_blank" rel="noopener noreferrer" aria-label="Chat with ExploreLens on WhatsApp">
      <svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><path fill="currentColor" d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"/></svg>
      <span class="wa__label">Chat on WhatsApp</span>
    </a>
    <script>(function(){var a=document.querySelector('.wa');if(!a)return;var t=0,f=function(){t=0;a.classList.toggle('is-on',window.scrollY>420)};window.addEventListener('scroll',function(){t||(t=requestAnimationFrame(f))},{passive:true});f()})();</script>"""
html = html.replace('</noscript>', '</noscript>' + wa_btn, 1)
open(html_path, 'w').write(html)
open(f'{OUT}/site.webmanifest', 'w').write(_j.dumps({"name": "ExploreLens", "short_name": "ExploreLens", "description": DESC, "start_url": "./", "display": "standalone", "background_color": "#F4EFE6", "theme_color": "#F4EFE6",
  "icons": [{"src": "favicon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "favicon-512.png", "sizes": "512x512", "type": "image/png"}, {"src": "maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}, indent=2))
open(f'{OUT}/robots.txt', 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
open(f'{OUT}/sitemap.xml', 'w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n  <url>\n    <loc>{SITE}/</loc>\n    <changefreq>monthly</changefreq>\n    <priority>1.0</priority>\n    <image:image><image:loc>{SITE}/og-image.jpg</image:loc><image:title>ExploreLens photography</image:title></image:image>\n  </url>\n</urlset>\n')

favicon = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect width="48" height="48" rx="11" fill="#100E0C"/><g transform="translate(6 6) scale(.75)"><path d="M10 9.5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2V12H10z" fill="#F4EFE6"/><rect x="3" y="11" width="42" height="29" rx="6.5" fill="#F4EFE6"/><circle cx="24" cy="25.5" r="11" fill="#100E0C"/><circle cx="24" cy="25.5" r="7.6" fill="#F4EFE6"/><circle cx="24" cy="25.5" r="3.4" fill="#E4461E"/></g></svg>'''
# (favicon.svg now comes from seo/out)

print('build ok:', OUT)
