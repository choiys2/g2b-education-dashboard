"""표지 삽화(직접 그린 등각 그림: 계단·책·사람)."""
# 표지 그림: 책 계단과 교사들(새로 그림)
def person(x,y,c,flip=1,book=1):
    return f'<g transform="translate({x} {y}) scale({flip} 1)"><path d="M-14 58q14 12 34 6l10 24h12l-10-38-24-8z" fill="#1b2f55"/><path d="M-18 18q14-14 30 0l4 42h-34z" fill="{c}"/><circle cx="-2" cy="-4" r="13" fill="#ffe0c9"/><path d="M-16-6q2-16 16-14q14 2 11 14q-8-7-17-5q-4 6-10 5z" fill="#1c2430"/><path d="M4 24l22 14" stroke="{c}" stroke-width="9" stroke-linecap="round"/>'+('<path d="M18 26l20-6 6 18-20 6z" fill="#fff" stroke="#24586a" stroke-width="2"/>' if book else '')+'</g>'
def slab(x,y,w,d,h,c1,c2,c3):
    return f'<path d="M{x} {y}l{w} {-w*.42} {d} {d*.42} {-w} {w*.42}z" fill="{c1}"/><path d="M{x} {y}v{h}l{d} {d*.42}v{-h}z" fill="{c2}"/><path d="M{x+d} {y+d*.42}v{h}l{w} {-w*.42}v{-h}z" fill="{c3}"/>'
A='<svg style="position:absolute;inset:0" width="794" height="1122" viewBox="0 0 794 1122">'
A+=slab(150,960,330,300,14,'#fff','#d9eef6','#bfdfec')
for i in range(6): A+=slab(300+i*34,846-i*32,130,60,30,['#fff','#e9f7fc'][i%2],'#24586a','#1b86b8')
A+=slab(470,640,190,150,12,'#fff','#d9eef6','#bfdfec')
for i,(c,t) in enumerate([('#1b5fa8',0),('#f2b632',12),('#3fae49',-6),('#e76a4c',8)]): A+=slab(330+t,926-i*17,120,64,15,c,'#fff','#fff')
A+=''.join(f'<rect x="{620+i*7}" y="{800-(i%3)*5}" width="6" height="{44+(i%3)*5}" fill="{["#fff","#1b5fa8","#bfe9f8","#24586a"][i%4]}"/>' for i in range(12))+'<path d="M612 846h100v6h-100z" fill="#24586a"/>'
A+='<g transform="translate(560 470)"><path d="M0 24L150 0V96L0 124Z" fill="#fff" stroke="#24586a" stroke-width="4"/><path d="M14 40l70-11M14 58l104-17M14 76l86-14" stroke="#8cc9e4" stroke-width="6"/><path d="M112 60q-2-22 14-22 15 2 10 17-3 6-10 9v8" fill="none" stroke="#0a6cb5" stroke-width="7" stroke-linecap="round"/><circle cx="126" cy="84" r="4.500" fill="#0a6cb5"/></g>'
A+=person(300,820,'#3fae49')+person(560,556,'#1b5fa8',-1)+person(515,585,'#f2b632')+person(250,905,'#f2b632')+person(560,900,'#1b5fa8',-1)+person(620,560,'#3fae49',-1,0)+person(640,880,'#e76a4c',-1)
A+='<g transform="translate(90 890)"><path d="M0 40q-4-40 10-60 10 24 4 60z M14 40q10-34 34-40-4 30-24 44z" fill="#1c7a62"/><path d="M-6 40h40l-6 34h-28z" fill="#fff"/></g><g fill="none" stroke="#fff" stroke-width="3"><path d="M470 700q-60 40-70 120" stroke-dasharray="3 8"/></g>'
ART=A+'</svg>'
