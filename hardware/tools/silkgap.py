# 印刷（白）と、レジストの窓・穴とのすき間。PCBWay の決まりは 0.15 mm 以上。文字の高さと線の太さ、WayWayWay の場所も見る
import pcbnew, math, design as d
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union
from shapely.strtree import STRtree
b=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); T=pcbnew.ToMM
def polys(ps):
    ps=pcbnew.SHAPE_POLY_SET(ps); o=[]
    for i in range(ps.OutlineCount()):
        R=lambda c:[(T(c.CPoint(k).x)-50,T(c.CPoint(k).y)-40) for k in range(c.PointCount())]
        p=Polygon(R(ps.Outline(i)),[R(ps.Hole(i,h)) for h in range(ps.HoleCount(i))]).buffer(0)
        if not p.is_empty: o.append(p)
    return o
X=lambda p:(T(p.x)-50,T(p.y)-40)
def shape(g):                 # 印刷の図形 1 つ
    if not hasattr(g,'GetShape') or g.Type()==pcbnew.PCB_TEXT_T: q=g.GetBoundingBox(); return [box(*X(q.GetOrigin()),*X(q.GetEnd()))]
    k=g.GetShape(); w=T(g.GetWidth())/2
    if k==pcbnew.SHAPE_T_POLY: return [p.buffer(w) if w>0 else p for p in polys(g.GetPolyShape())]
    if k==pcbnew.SHAPE_T_SEGMENT: return [LineString([X(g.GetStart()),X(g.GetEnd())]).buffer(w)]
    if k==pcbnew.SHAPE_T_CIRCLE: r=T(g.GetRadius()); c=Point(X(g.GetCenter())); return [c.buffer(r+w) if g.IsFilled() else c.buffer(r+w).difference(c.buffer(r-w))]
    if k==pcbnew.SHAPE_T_ARC: return [LineString([X(g.GetStart()),X(g.GetArcMid()),X(g.GetEnd())]).buffer(w)]
    if k==pcbnew.SHAPE_T_RECT: x0,y0=X(g.GetStart()); x1,y1=X(g.GetEnd()); return [box(min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1)).exterior.buffer(w)]
    raise Exception(k)
bad=0
for nm,si,ma,cu in(('表',pcbnew.F_SilkS,pcbnew.F_Mask,pcbnew.F_Cu),('裏',pcbnew.B_SilkS,pcbnew.B_Mask,pcbnew.B_Cu)):
    S=[]; W=[]
    for g in b.GetDrawings():
        if g.GetLayer()==si: S+=[(p,'板') for p in shape(g)]
    for f in b.GetFootprints():
        for g in f.GraphicalItems():
            if g.GetLayer()==si and not isinstance(g,pcbnew.FP_TEXT): S+=[(p,f.GetReference()) for p in shape(g)]
        for a in f.Pads():
            if a.IsOnLayer(ma): W+=[(p.buffer(T(a.GetSolderMaskExpansion())),f.GetReference()+'.'+a.GetNumber()) for p in polys(a.GetEffectivePolygon())]
            if a.GetDrillSize().x>0 and a.IsOnLayer(ma):      # レジストでふさいだビアは数えない
                q=a.GetPosition(); W.append((Point(T(q.x)-50,T(q.y)-40).buffer(max(T(a.GetDrillSize().x),T(a.GetDrillSize().y))/2),f.GetReference()+' 穴'))
    tr=STRtree([w[0] for w in W]); mn=9; L=[]
    for s,r in S:
        for j in tr.query(s.buffer(.3)):
            e=s.distance(W[j][0]); mn=min(mn,e)
            if e<.15: c=s.intersection(W[j][0].buffer(.16)).centroid; L.append((round(e,3),r,W[j][1],round(c.x,1),round(c.y,1)))
    bad+=len(L); print(nm,'印刷の形',len(S),'窓と穴',len(W),'すき間の最小 %s'%('%.3f mm'%mn if mn<9 else '0.3 mm より広い'),'0.15 mm より狭い所',len(L)); [print('   ',x) for x in sorted(set(L))[:25]]
    U=unary_union([s for s,_ in S]); A=lambda p:p.area
    thin=U.difference(U.buffer(-.0745,join_style=2).buffer(.0755,join_style=2)); near=U.buffer(.065,join_style=2).buffer(-.066,join_style=2).difference(U)
    f=lambda g,a:[p for p in getattr(g,'geoms',[g]) if p.area>a]
    print('   線が 0.15 mm より細い所',len(f(thin,.002)),'印刷どうしが 0.13 mm より近い所',len(f(near,.002)),[tuple(round(v,1) for v in p.centroid.coords[0]) for p in (f(thin,.002)+f(near,.002))[:12]])
    if nm=='裏':
        x0,y0,x1,y1=d.QA; q=box(x0,y0,x1,y1); n=min((q.distance(w[0]),w[1]) for w in W); print('QR の範囲から、いちばん近い窓・穴まで %.2f mm（%s）'%n)

print('0.15 mm より狭い所の合計',bad)
