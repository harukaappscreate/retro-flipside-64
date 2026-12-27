# 面（GND・3.3 V・5 V）のつながりの細さ：幅 W mm の道だけを通って、全部のビアが 1 つにつながるか
import pcbnew,sys; from shapely.geometry import Polygon, Point, LineString; from shapely.ops import unary_union
b=pcbnew.LoadBoard('../'+__import__('design').NAME+'.kicad_pcb'); T=pcbnew.ToMM; X=lambda p:(T(p.x)-50,T(p.y)-40); show='-v' in sys.argv
for z in b.Zones():
    ly=z.GetLayer(); n=z.GetNetname()
    if ly in(pcbnew.F_Cu,pcbnew.B_Cu): continue
    ps=pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(ly)); ps.Unfracture(pcbnew.SHAPE_POLY_SET.PM_FAST); G=[]
    for i in range(ps.OutlineCount()):
        R=lambda o:[X(o.CPoint(k)) for k in range(o.PointCount())]
        G.append(Polygon(R(ps.Outline(i)),[R(ps.Hole(i,h)) for h in range(ps.HoleCount(i))]))
    V=[X(t.GetPosition()) for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and t.GetNetname()==n]
    u=unary_union(G+[Point(v).buffer(.3) for v in V]+[LineString([X(t.GetStart()),X(t.GetEnd())]).buffer(T(t.GetWidth())/2) for t in b.GetTracks() if t.Type()!=pcbnew.PCB_VIA_T and t.GetLayer()==ly and t.GetNetname()==n and t.GetLength()>0])
    print(b.GetLayerName(ly),n,'面積 %.0f mm2'%u.area,'ビア',len(V))
    for W in(.2,.25,.3,.4,.5,.6,.8):
        e=u.buffer(-W/2+.001); L=list(e.geoms) if hasattr(e,'geoms') else [e]; c={}
        for v in V:
            d=[l.distance(Point(v)) for l in L]; c.setdefault(d.index(min(d)),[]).append((round(v[0],1),round(v[1],1)))
        g=sorted(c.values(),key=len,reverse=True); print('   幅 %.2f：'%W,[len(x) for x in g],g[1:] if show and len(g)>1 else '')
