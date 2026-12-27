# できた基板を design.py と突き合わせる＋電源の線の太さを見る
import pcbnew,math,collections,design as d
b=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); T=pcbnew.ToMM
want={(p['ref'],k):n for p in d.PARTS for k,n in p['pins'].items()}; bad=0; cnt=0
fps={f.GetReference():f for f in b.GetFootprints()}
for p in d.PARTS:
    for a in fps[p['ref']].Pads():
        if a.GetNumber()=='' : continue
        cnt+=1; n=a.GetNetname(); 
        if (want.get((p['ref'],a.GetNumber())) or '')!=n: bad+=1; print('違い',p['ref'],a.GetNumber(),n)
print('基板のパッド',cnt,'設計との違い',bad,'部品',len(fps))

L=collections.defaultdict(lambda:collections.Counter()); v=collections.Counter(); vn=collections.Counter()
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: v['via']+=1; vn[t.GetNetname()]+=1
    else: L[t.GetNetname()][round(T(t.GetWidth()),2)]+=T(t.GetLength())
for n in('VBUS','5V0','3V3','USB_DP','USB_DM','GND',*[f'K{r}A' for r in range(1,9)]): print(n,{k:round(x,1) for k,x in sorted(L[n].items())},'via',vn[n])
print('ビア',v['via'],'線の合計 %.0f mm'%sum(sum(c.values()) for c in L.values()))

# QR の範囲（裏）：ビア、穴、裏の線、金、ほかの文字が 1 つもないか。GND の面だけがあること
x0,y0,x1,y1=d.QA; X=lambda p:(T(p.x)-50,T(p.y)-40); inn=lambda q,m=0:x0-m<q[0]<x1+m and y0-m<q[1]<y1+m; c=collections.Counter()
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: c['via']+=inn(X(t.GetPosition()),.3)
    elif t.GetLayer()==pcbnew.B_Cu: c['back track']+=inn(X(t.GetStart()),.1) or inn(X(t.GetEnd()),.1)
for f in b.GetFootprints():
    for a in f.Pads(): c['hole']+=a.GetDrillSize().x>0 and inn(X(a.GetPosition()),1.6); c['back pad']+=a.IsOnLayer(pcbnew.B_Cu) and inn(X(a.GetPosition()),1.6)
for g in b.GetDrawings():
    if g.GetLayer()==pcbnew.B_Mask: c['back mask window']+=1
    if g.GetLayer()==pcbnew.B_SilkS and g.Type()==pcbnew.PCB_TEXT_T: c['text']+=inn(X(g.GetPosition()),2)
ps=[z for z in b.Zones() if z.GetLayer()==pcbnew.B_Cu][0].GetFilledPolysList(pcbnew.B_Cu); q=pcbnew.SHAPE_POLY_SET(); q.NewOutline(); [q.Append(pcbnew.FromMM(50+x),pcbnew.FromMM(40+y)) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]; ps=pcbnew.SHAPE_POLY_SET(ps); ps.BooleanIntersection(q,pcbnew.SHAPE_POLY_SET.PM_FAST)
print('QR の範囲：',{k:int(c[k]) for k in('via','back track','hole','back pad','back mask window','text')},'裏の GND の面 %.2f %%'%(100*ps.Area()/1e12/((x1-x0)*(y1-y0))))
