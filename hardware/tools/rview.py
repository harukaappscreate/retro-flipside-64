# 配線の途中を見る絵（上の帯）
import sys,json,place as q,fixed as fx,design as d
from PIL import Image,ImageDraw
S=16; W,H=int(d.BW*S),int(33*S); J=json.load(open(sys.argv[2])); N=J['names']; im=Image.new('RGB',(W,H),(20,24,22)); D=ImageDraw.Draw(im,'RGBA'); C=[(220,70,60,190),(200,190,60,190),(70,120,230,190)]
for p in q.PARTS:
    g=p['g']; 
    if g['crt'][1]>33: continue
    D.rectangle([v*S for v in g['crt']],outline=(110,110,110)); D.text((g['crt'][0]*S+2,g['crt'][1]*S+1),p['ref'],fill=(170,170,170))
    for a in g['pads']: D.rectangle([(a['x']-a['w']/2)*S,(a['y']-a['h']/2)*S,(a['x']+a['w']/2)*S,(a['y']+a['h']/2)*S],fill=(170,130,60,160))
seg=[(n,l,a,b,c,e,w,0) for n,l,a,b,c,e,w in fx.SEG]; via=[(x,y,0) for n,x,y in fx.VIA]
for l in open(sys.argv[1]):
    a=l.split(); n=N[int(a[1])]
    if a[0]=='S': seg.append((n,int(a[7]),*map(float,a[2:7]),int(a[8])))
    else: via.append((float(a[2]),float(a[3]),int(a[4])))
for n,l,a,b,c,e,w,cf in sorted(seg,key=lambda s:-s[1]): D.line([a*S,b*S,c*S,e*S],fill=(255,0,255,255) if cf else C[l],width=max(1,int(w*S)))
for x,y,cf in via: D.ellipse([(x-.3)*S,(y-.3)*S,(x+.3)*S,(y+.3)*S],fill=(255,0,255) if cf else (210,210,210)); 
im.save('/tmp/rv.png')
