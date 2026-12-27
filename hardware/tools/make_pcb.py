# 置き場所と配線の結果から KiCad 7 の基板を作る。4 層：表 / GND / 5 V（上の左だけ 3.3 V） / 裏
import sys, json, math, os, re, pcbnew
from pcbnew import ToMM, VECTOR2I
import design, place, fixed as fx, qr
from shapely.geometry import Polygon, box as sbox, Point, LineString
from shapely.ops import unary_union
from shapely import affinity
OUT='../'; NAME=design.NAME; OX,OY=50.0,40.0; HERE=os.path.dirname(os.path.abspath(__file__))
rec=json.load(open(OUT+'symbol_records.json')); BW,BH=design.BW,design.BH
MM=lambda v:pcbnew.FromMM(float(v))
def V(x,y): return VECTOR2I(MM(round(float(OX+x),4)),MM(round(float(OY+y),4)))
F,I1,I2,B=pcbnew.F_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu,pcbnew.B_Cu; FS,BS,FM,BM=pcbnew.F_SilkS,pcbnew.B_SilkS,pcbnew.F_Mask,pcbnew.B_Mask; E=pcbnew.Edge_Cuts
b=pcbnew.BOARD(); b.SetCopperLayerCount(4); b.SetLayerName(I1,'GND'); b.SetLayerName(I2,'PWR_5V')
ds=b.GetDesignSettings(); ds.SetBoardThickness(MM(1.6)); ds.m_TrackMinWidth=MM(.15); ds.m_ViasMinSize=MM(.6); ds.m_MinThroughDrill=MM(.2); ds.m_MinClearance=MM(.15); ds.m_CopperEdgeClearance=MM(.3); ds.m_HoleToHoleMin=MM(.25); ds.m_SilkClearance=0; ds.m_NetSettings.m_DefaultNetClass.SetClearance(MM(.15)); ds.m_HoleClearance=MM(.18)
nets={}
for p in design.PARTS:
    for n in p['pins'].values():
        if n and n not in nets: ni=pcbnew.NETINFO_ITEM(b,n); b.Add(ni); nets[n]=ni
mx=0
for p in place.PARTS:
    lib,name=p['fp'].split(':'); f=pcbnew.FootprintLoad(OUT+'lib/ReversiParts.pretty',name); f.SetFPID(pcbnew.LIB_ID(lib,name)); f.SetReference(p['ref']); f.SetValue(p['value'])
    b.Add(f); f.SetPosition(V(*p['pos'])); f.SetOrientationDegrees(p['rot'])
    r=rec[p['ref']]; f.SetPath(pcbnew.KIID_PATH('/'+r['sheet']+'/'+r['sym'])); f.SetProperty('Sheetname',r['sheetname']); f.SetProperty('Sheetfile',r['sheetfile'])
    if p['mpn']: f.SetProperty('MPN',p['mpn'])
    if p['nobom']: f.SetAttributes(f.GetAttributes()|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    for a in f.Pads():
        n=p['pins'].get(a.GetNumber())
        if n: a.SetNet(nets[n])
    G=sorted((round(a['x'],2),round(a['y'],2)) for a in p['g']['pads']); H=sorted((round(ToMM(a.GetPosition().x)-OX,2),round(ToMM(a.GetPosition().y)-OY,2)) for a in f.Pads() if a.GetNumber() or a.GetAttribute()!=pcbnew.PAD_ATTRIB_SMD)
    e=max([min(math.hypot(u[0]-v[0],u[1]-v[1]) for v in H) for u in G]+[0]); mx=max(mx,e)
    if len(G)!=len(H) or e>.03: print('位置の違い',p['ref'],len(G),len(H),e)
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
print('KiCad と計算の位置の差 最大 %.3f mm'%mx)
def shp(layer,w,kind): s=pcbnew.PCB_SHAPE(b); s.SetLayer(layer); s.SetWidth(MM(w)); s.SetShape(kind); return s
def line(x0,y0,x1,y1,layer=FS,w=.15): s=shp(layer,w,pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(x0,y0)); s.SetEnd(V(x1,y1)); b.Add(s)
def disc(x,y,r,layer=FS): s=shp(layer,0,pcbnew.SHAPE_T_CIRCLE); s.SetStart(V(x,y)); s.SetEnd(V(x+r,y)); s.SetFilled(True); b.Add(s)
def arc3(p,m,q,layer=E,w=.1): k=shp(layer,w,pcbnew.SHAPE_T_ARC); k.SetArcGeometry(V(*p),V(*m),V(*q)); b.Add(k)
def geo(g,layer):          # shapely の形を、穴を切り開いた多角形にして置く
    n=0
    for g_ in (g.geoms if hasattr(g,'geoms') else [g]):
        if g_.is_empty or g_.geom_type!='Polygon': continue
        ps=pcbnew.SHAPE_POLY_SET(); ps.NewOutline(); [ps.Append(MM(round(OX+x,4)),MM(round(OY+y,4))) for x,y in list(g_.exterior.coords)[:-1]]
        for h in g_.interiors: hi=ps.NewHole(0); [ps.Append(MM(round(OX+x,4)),MM(round(OY+y,4)),0,hi) for x,y in list(h.coords)[:-1]]
        ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
        for i in range(ps.OutlineCount()): one=pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.Outline(i)); s=shp(layer,0,pcbnew.SHAPE_T_POLY); s.SetFilled(True); s.SetPolyShape(one); b.Add(s); n+=1
    return n
# ---- 外形
r=design.RAD; k_=r*(1-math.sqrt(.5))
line(r,0,BW-r,0,E,.1); line(BW,r,BW,BH-r,E,.1); line(BW-r,BH,r,BH,E,.1); line(0,BH-r,0,r,E,.1)
arc3((BW-r,0),(BW-k_,k_),(BW,r)); arc3((BW,BH-r),(BW-k_,BH-k_),(BW-r,BH)); arc3((r,BH),(k_,BH-k_),(0,BH-r)); arc3((0,r),(k_,k_),(r,0))
# ---- 配線
J=json.load(open('route_best.json')); names=J['names']; LY=[F,I2,B]; nt=nv=0; vias=[(x,y,n) for n,x,y in fx.VIA]+[(x,y,n) for x,y,n in design.PREVIA]
def track(n,l,x0,y0,x1,y1,w): t=pcbnew.PCB_TRACK(b); t.SetStart(V(x0,y0)); t.SetEnd(V(x1,y1)); t.SetWidth(MM(w)); t.SetLayer(LY[l]); t.SetNet(nets[n]); b.Add(t)
for l in open('route_best.txt'):
    a=l.split(); n=names[int(a[1])]
    if a[0]=='S': track(n,int(a[7]),*map(float,a[2:7])); nt+=1
    else: vias.append((float(a[2]),float(a[3]),n))
for n,l,x0,y0,x1,y1,w in fx.SEG: track(n,l,x0,y0,x1,y1,w); nt+=1
seen=set()
for x,y,n in vias:
    if (round(x,2),round(y,2)) in seen: continue
    seen.add((round(x,2),round(y,2))); v=pcbnew.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetDrill(MM(.3)); v.SetWidth(MM(.6)); v.SetNet(nets[n]); b.Add(v); nv+=1
print('線',nt,'ビア',nv)
# ---- 印刷：自作のドット文字（haruka_apps_8.bdf）
G8={int(m[1]):m[2].split() for m in re.finditer(r'STARTCHAR.*?ENCODING (\d+).*?BITMAP\n(.*?)ENDCHAR',open(HERE+'/haruka_apps_8.bdf').read(),re.S)}
def dots(s,x,y,h,anchor='l',back=False):      # h = 7 ドットの高さ（mm）、y は上の端。back は裏から読む向き
    u=h/7; w=len(s)*8*u-u; x0=0 if anchor=='l' else -w if anchor=='r' else -w/2; o=[]
    for k,ch in enumerate(s):
        for r_,q in enumerate(G8[ord(ch)][:8]):
            v=int(q,16); n=len(q)*4; c=0
            while c<8:
                if v>>(n-1-c)&1:
                    e=c
                    while e<8 and v>>(n-1-e)&1: e+=1
                    a0=x0+(k*8+c)*u-.002; a1=a0+(e-c)*u+.004; o.append(sbox(x+a0,y+r_*u-.002,x+a1,y+(r_+1)*u+.002) if not back else sbox(x-a1,y+r_*u-.002,x-a0,y+(r_+1)*u+.002)); c=e
                else: c+=1
    return unary_union(o)
exec(open(HERE+'/silk.py').read())
# ---- 組み立て機の目印（表 3 つ）
for i,(x,y) in enumerate(design.FID):
    f=pcbnew.FootprintLoad(OUT+'lib/ReversiParts.pretty','Fiducial_1mm_Mask2mm'); f.SetFPID(pcbnew.LIB_ID('ReversiParts','Fiducial_1mm_Mask2mm')); f.SetReference(f'FID{i+1}'); b.Add(f); f.SetPosition(V(x,y))
    f.SetAttributes(f.GetAttributes()|pcbnew.FP_BOARD_ONLY|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES); f.Reference().SetVisible(False); f.Value().SetVisible(False)
# ---- ベタ
def zone(layer,net,pts,pri=0,solid=False,clr=.2):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(nets[net]); o=z.Outline(); o.NewOutline()
    for x,y in pts: o.Append(MM(OX+x),MM(OY+y))
    z.SetLocalClearance(MM(clr)); z.SetMinThickness(MM(.2)); z.SetThermalReliefGap(MM(.2)); z.SetThermalReliefSpokeWidth(MM(.3)); z.SetAssignedPriority(pri)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THT_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
bx=lambda x0,y0,x1,y1:[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
body=sbox(.5+r,.5+r,BW-.5-r,BH-.5-r).buffer(r,quad_segs=8); full=list(body.exterior.coords)[:-1]
zone(F,'GND',list(body.intersection(sbox(0,0,BW,31.1)).exterior.coords)[:-1]); zone(I1,'GND',full); zone(I2,'5V0',full); zone(I2,'3V3',bx(*design.Z3V3),1); zone(B,'GND',full)
zone(F,'5V0',design.Z5F,2)
b.Save(OUT+NAME+'.kicad_pcb'); print('保存')
