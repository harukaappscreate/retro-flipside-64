# 部品の場所（全部 design.py で決めてある）から、パッドと外枠を計算し、重なりを確かめる
import math, fplib
from design import *
def rotp(x,y,r):
    if r%90==0: return {0:(x,y),90:(y,-x),180:(-x,-y),270:(-y,x)}[int(r%360)]
    a=math.radians(r); return (x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a))
def geom(p):
    f=fplib.fp(p['fp'])
    def tr(x,y): x,y=rotp(x,y,p['rot']); return x+p['pos'][0],y+p['pos'][1]
    def trb(b): q=[tr(x,y) for x in(b[0],b[2]) for y in(b[1],b[3])]; X=[a for a,_ in q]; Y=[a for _,a in q]; return (min(X),min(Y),max(X),max(Y))
    crt=f['crt']
    if p['kind']=='S3': b=f['fab']; crt=(b[0]-.75,b[1]-.3,b[2]+.75,b[3]+.75)
    if p['kind']=='HOLE': crt=(-3.2,-3.2,3.2,3.2)          # M3 の頭（直径 6 まで）
    pads=[]
    for q in f['pads']:
        if not q['n'] and q['t']=='smd': continue
        x,y=tr(q['x'],q['y']); w,h=(q['w'],q['h']) if p['rot']%180==0 else (q['h'],q['w']); d=q['d'] and (q['d'] if p['rot']%180==0 else q['d'][::-1])
        pads.append(dict(n=q['n'],t=q['t'],s=q['s'],x=x,y=y,w=w,h=h,d=d))
    return dict(crt=trb(crt),fab=trb(f['fab']),pads=pads)
hit=lambda a,b,g=0:a[0]<b[2]+g and b[0]<a[2]+g and a[1]<b[3]+g and b[1]<a[3]+g
for p in PARTS: p['g']=geom(p)
if __name__=='__main__':
    err=[]
    for i,a in enumerate(PARTS):
        c=a['g']['crt']
        if a['kind'] not in('USB','HOLE') and (c[0]<.5 or c[1]<.5 or c[2]>BW-.5 or c[3]>BH-.5): err.append(('縁',a['ref'],a['value'],c))
        for b in PARTS[i+1:]:
            if hit(c,b['g']['crt'],-.005): err.append((a['ref'],a['value'],b['ref'],b['value'],tuple(round(v,2) for v in c),tuple(round(v,2) for v in b['g']['crt'])))
    print('部品',len(PARTS),'重なり',len(err)); [print(' ',e) for e in err[:40]]
