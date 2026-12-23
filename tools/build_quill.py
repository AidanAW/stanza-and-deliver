"""Draws img/quill.svg: a goose quill standing in a glass ink pot. Run from the repo root: python3 tools/build_quill.py"""
import math, random
random.seed(4)
P0, P1, P2, P3 = (110, 213), (148, 142), (205, 70), (330, 22)          # the shaft, nib to tip
def at(t): u=1-t; return [u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(P0,P1,P2,P3)]
def nrm(t):
    a,b=at(max(0,t-.01)),at(min(1,t+.01)); dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy); return dx/l,dy/l
f=lambda *v:' '.join(f'{x:.1f}' for x in v)
barbs=[]
def side(sign,wide,start):
    edge=[]; n=150
    for i in range(n+1):
        s=i/n; t=start+(1-start)*s; x,y=at(t); tx,ty=nrm(t); nx,ny=-ty*sign,tx*sign
        w=wide*(math.sin(math.pi*min(1,s*1.02)**.62)**.75 if s<.98 else .1)*(1+.05*math.sin(i*.9))
        if i in (38,39,83): w*=.62                                      # small splits in the vane
        lean=w*.95; ex,ey=x+nx*w+tx*lean,y+ny*w+ty*lean
        cx,cy=x+nx*w*.55+tx*lean*.25,y+ny*w*.55+ty*lean*.25
        edge.append((ex,ey)); barbs.append((x,y,cx,cy,ex,ey,sign,random.random()))
    body='M'+f(*at(start))+' L'+' L'.join(f(*e) for e in edge)+' L'+f(*at(1))
    back=' L'.join(f(*at(1-(1-start)*k/20)) for k in range(21))
    return body+' L'+back+'Z'
upper=side(-1,30,.30); lower=side(1,40,.36)
def strokes(sign,cols):
    out=''
    for k,c in enumerate(cols):
        d=''.join(f'M{f(b[0],b[1])}Q{f(b[2],b[3],b[4],b[5])}' for b in barbs if b[6]==sign and int(b[7]*len(cols))==k)
        out+=f'<path d="{d}" stroke="{c}"/>'
    return out
shaft='M'+' L'.join(f(*at(k/24)) for k in range(25))
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 330">
<defs>
<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#0d1420"/><stop offset=".18" stop-color="#3f5570"/><stop offset=".3" stop-color="#1b2739"/><stop offset=".72" stop-color="#121a28"/><stop offset=".9" stop-color="#34465e"/><stop offset="1" stop-color="#0b111b"/></linearGradient>
<linearGradient id="b" x1="0" x2="1"><stop offset="0" stop-color="#5b3f16"/><stop offset=".25" stop-color="#e2bd6a"/><stop offset=".5" stop-color="#a67a30"/><stop offset=".85" stop-color="#d0a550"/><stop offset="1" stop-color="#4c3411"/></linearGradient>
<linearGradient id="v" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#cfc7b6"/><stop offset=".6" stop-color="#eee9dd"/><stop offset="1" stop-color="#b9ae9a"/></linearGradient>
<filter id="s" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="7"/></filter>
</defs>
<g filter="url(#s)" opacity=".55"><ellipse cx="136" cy="300" rx="84" ry="17"/><path d="M150 290L330 118 372 96 350 150 178 300Z" opacity=".55"/></g>
<path d="M50 252 C46 236 62 226 78 222 L146 222 C162 226 178 236 174 252 L170 292 C166 306 58 306 54 292Z" fill="url(#g)"/>
<path d="M61 250 C60 240 70 234 80 231 L78 288 C68 288 64 284 63 278Z" fill="#9fb6d0" opacity=".28"/>
<path d="M58 288 C80 300 144 300 166 288" fill="none" stroke="#6d86a6" stroke-width="1.5" opacity=".5"/>
<path d="M78 210 L146 210 L146 224 C132 231 92 231 78 224Z" fill="url(#b)"/>
<ellipse cx="112" cy="209" rx="37" ry="10.5" fill="url(#b)"/><ellipse cx="112" cy="209" rx="29" ry="7.4" fill="#05080f"/><path d="M88 212 C100 217 124 217 136 212 C126 209 98 209 88 212Z" fill="#26364f"/>
<g fill="none" stroke-linecap="round">
<path d="{lower}" fill="url(#v)" stroke="none"/><g stroke-width=".9" opacity=".75">{strokes(1,['#a89d88','#fbf8f0','#8c8069'])}</g>
<path d="{upper}" fill="url(#v)" stroke="none"/><g stroke-width=".9" opacity=".75">{strokes(-1,['#c4baa6','#ffffff','#9b907a'])}</g>
<path d="{shaft}" stroke="#7d6a47" stroke-width="4.6"/><path d="{shaft}" stroke="#f1e6cb" stroke-width="2.4"/>
</g>
<path d="M83 211 C92 218.500 132 218.500 141 211 L141 215 C132 222 92 222 83 215Z" fill="url(#b)"/>
</svg>'''
open('img/quill.svg','w').write(svg); print(len(svg))
