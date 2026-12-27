# 上の帯（盤の外、y 31.6 まで）だけを自動で配線するための入力を作る。盤の中は fixed.py が全部引いてある
import json, math
import place as q, fixed as fx, design as d
from collections import defaultdict
from shapely.geometry import LineString, Point, box
PARTS=q.PARTS; BW,RH=d.BW,31.7
CL={'VBUS':3,'3V3':2,'GND':2,'5V0':2}
names=sorted({n for p in PARTS for n in p['pins'].values() if n}); nid={n:i for i,n in enumerate(names)}
K=[]   # 物：kind a b c d r mask tr vi clr net
def obj(kind,a,b,c,e,r,mask,tr,vi,clr,net=-1): K.append((kind,a,b,c,e,r,mask,int(tr),int(vi),clr,net))
for b in((-10,-10,BW+10,0),(-10,-10,0,60),(BW,-10,BW+10,60)): obj(0,*b,0,7,1,1,.5)
obj(0,-10,31.55,BW+10,60,0,7,1,1,0)
for cx,cy in((0,0),(BW,0)): obj(0,cx-1.6,cy-1.6,cx+1.6,cy+1.6,0,7,1,1,0)
for x,y in d.HOLES[:2]: obj(1,x,y,0,0,3.3,7,1,1,.1)                            # ねじの頭
for x,y in d.FID: obj(1,x,y,0,0,1.0,1,1,1,.3)
PRE=[]; pads=[]; units=[]; bynet=defaultdict(list); grp=defaultdict(list)
def pad(n,mask,s,cx,cy,md,smd,cl): pads.append((nid[n] if n else -1,mask,*s,cx,cy,md,smd,cl)); return len(pads)-1
for n,l,x0,y0,x1,y1,w in fx.SEG:
    if min(y0,y1)>33: continue
    grp[n].append(pad(n,1<<l,(2,x0,y0,x1,y1,w/2),(x0+x1)/2,min(y0,y1,30.6) if y0!=y1 else y0,w,0,1 if w<.35 else 2))
for n,x,y in fx.VIA:
    PRE.append((x,y,n))
    if y<33: grp[n].append(pad(n,7,(1,x,y,0,0,.3),x,y,.6,0,3)); obj(1,x,y,0,0,0,7,0,1,.3)
def pre(x,y,n): PRE.append((x,y,n)); obj(1,x,y,0,0,.3,7,1,1,.16,nid[n]); obj(1,x,y,0,0,0,7,0,1,.3)
R={p['ref']:p for p in PARTS}
for x,y,n in d.PREVIA: pre(x,y,n)
for p in PARTS:
    if p['pos'][1]>31.7 or p['kind']=='HOLE': continue
    for a in p['g']['pads']:
        mask=1; w,h=a['w'],a['h']; md=min(w,h)
        if a['t']=='np_thru_hole': obj(1,a['x'],a['y'],0,0,w/2,7,1,1,.27); continue
        if a['t']!='smd': mask=7
        n=p['pins'].get(a['n'])
        if a['s']=='circle': s=(1,a['x'],a['y'],0,0,w/2)
        elif a['s']=='oval': r=md/2; s=(2,a['x']-(w/2-r),a['y']-(h/2-r),a['x']+(w/2-r),a['y']+(h/2-r),r)
        else: s=(0,a['x']-w/2,a['y']-h/2,a['x']+w/2,a['y']+h/2,0)
        cl=3 if md>=.95 else 2 if md>=.45 else 1 if md>=.29 else 0
        i=pad(n,mask,s,a['x'],a['y'],md,int(a['t']=='smd'),cl)
        if not n: continue
        if n in('GND','3V3','5V0'):
            if a['t']!='smd' or p['kind']=='S3' and a['n']=='41': continue
            if any(m==n and abs(x-a['x'])<w/2+.4 and abs(y-a['y'])<h/2+.4 for x,y,m in d.PREVIA): continue
            units.append((nid[n],1,CL[n],0 if p['kind'] in('IC','USB','S3') else 5,[i],[]))
        else: bynet[n].append(i)
crit={'USB_DP':-5,'USB_DM':-5,'VBUS':-6,'CC1':-3,'CC2':-3}
def comps(ids):
    G=[]; par=list(range(len(ids)))
    for i in ids: _,m,k,a,b,c,e,rr=pads[i][:8]; G.append((m,box(a,b,c,e) if k==0 else Point(a,b).buffer(rr) if k==1 else LineString([(a,b),(c,e)]).buffer(rr)))
    def f(i):
        while par[i]!=i: i=par[i]
        return i
    for i in range(len(ids)):
        for j in range(i):
            if f(i)!=f(j) and G[i][0]&G[j][0] and G[i][1].distance(G[j][1])<1e-3: par[f(i)]=f(j)
    o=defaultdict(list); [o[f(k)].append(ids[k]) for k in range(len(ids))]; return sorted(o.values(),key=len,reverse=True)
one=[]
for n in sorted(set(bynet)|{g for g in grp if g not in('GND','3V3','5V0')}):
    v=bynet[n]; g=grp.get(n,[])
    if g and not v: continue
    if g:
        cc=comps(g+v); g=max(cc,key=lambda c:sum(pads[i][1]!=1 for i in c)); w=[]
        for c in cc:
            k=[i for i in c if i in v]
            if c is not g and k: w.append(max(k,key=lambda i:pads[i][12]))
        v=w
        if not v: continue
    if not v or len(v)+(1 if g else 0)<2: one.append(n); continue
    pts=[pads[i][8:10] for i in v]; L=max(a[0] for a in pts)-min(a[0] for a in pts)+max(a[1] for a in pts)-min(a[1] for a in pts)
    units.append((nid[n],0,CL.get(n,0),crit.get(n,10+L/10),v,g))
z3=d.Z3V3
with open('/tmp/route.in','w') as f:
    f.write(f'{BW} {RH} {len(names)}\n{len(K)}\n'); [f.write(' '.join(f'{x:g}' for x in k)+'\n') for k in K]
    f.write(f'{len(pads)}\n'); [f.write(' '.join(f'{x:.6g}' for x in k)+'\n') for k in pads]
    f.write(f'{len(units)}\n'); [f.write(f'{a} {b} {c} {e:g} {len(v)} '+' '.join(map(str,v))+f' {len(g)} '+' '.join(map(str,g))+'\n') for a,b,c,e,v,g in units]
    f.write(f"1\n1 {z3[0]} {z3[1]} {z3[2]} {z3[3]}\n{nid['5V0']} {nid['3V3']}\n0\n")
json.dump(dict(names=names,pre=PRE),open('/tmp/route.json','w'))
if __name__=='__main__': print('物',len(K),'端子',len(pads),'まとまり',len(units),'1 点だけ',one)
