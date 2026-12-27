# ライブラリに形が無い部品の立体（VRML、自作）。1 = 1 mm で書き、KiCad の目盛り（2.54 mm）に直す。y は上向き
import os, math
OUT='../lib/ReversiParts.3dshapes/'; os.makedirs(OUT,exist_ok=True); K=1/2.54
def shape(pts,faces,col,em=None,shin=.35,crease=.6,tr=0):
    c='%.3f %.3f %.3f'; m=f"diffuseColor {c%tuple(col)} specularColor {c%tuple(min(1,.2+.2*v) for v in col)} shininess {shin}"+(f" emissiveColor {c%tuple(em)}" if em else '')+(f" transparency {tr}" if tr else '')
    return ("Shape { appearance Appearance { material Material { "+m+" } } geometry IndexedFaceSet { solid FALSE creaseAngle %.2f coord Coordinate { point [ "%crease
        +', '.join('%.4f %.4f %.4f'%tuple(v*K for v in p) for p in pts)+" ] } coordIndex [ "+' '.join(' '.join(map(str,f))+' -1' for f in faces)+" ] } }\n")
def box(x0,y0,z0,x1,y1,z1,col,em=None):
    p=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
    return shape(p,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],col,em,crease=0)
def lathe(prof,col,n=48,em=None,tr=0):   # prof: (半径, 高さ) を下から上へ
    p=[];f=[]
    for r,z in prof:
        for i in range(n): a=2*math.pi*i/n; p.append((r*math.cos(a),r*math.sin(a),z))
    for k in range(len(prof)-1):
        for i in range(n): j=(i+1)%n; f.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
    f.append(tuple(range((len(prof)-1)*n,len(prof)*n))); f.append(tuple(range(n-1,-1,-1))); return shape(p,f,col,em,tr=tr)
def save(n,*s): open(OUT+n+'.wrl','w').write('#VRML V2.0 utf8\n# RETRO FLIPSIDE 64, (c) 2026 haruka_apps, MIT License\n'+''.join(s))
DARK=(.075,.075,.08); METAL=(.72,.72,.74); STEEL=(.62,.63,.65)
# C&K PTS645SL43：本体 6 x 6、押す所は直径 3.5、高さ 4.3。押す所の色は、1.6 N が青、1.3 N が黒
def button(n,col): save(n,box(-3,-3,.05,3,3,3.15,DARK),box(-3,-3,3.15,3,3,3.45,STEEL),
    lathe([(1.75,3.45),(1.75,4.1),(1.6,4.26),(1.35,4.3),(.01,4.3)],col),*[box(sx*3.9-.85,sy*2.25-.35,0,sx*3.9+.85,sy*2.25+.35,.2,METAL) for sx in(-1,1) for sy in(-1,1)])
button('Button_PTS645_4.3mm',(.09,.09,.095))
def led(n,col,halo=None): save(n,box(-1.1,-1,0,1.1,1,.5,(.95,.94,.90)),box(-.95,-.85,.5,.95,.85,.84,col,col if 'lit' in n else None),*[box(sx*.915-.25,sy*.55-.3,0,sx*.915+.25,sy*.55+.3,.12,METAL) for sx in(-1,1) for sy in(-1,1)],
    *[lathe([(r,.86+.01*k),(r,.861+.01*k),(.01,.861+.01*k)],halo,40,em=halo,tr=t) for k,(r,t) in enumerate(((1.7,.72),(2.4,.80),(3.1,.87),(3.9,.92)))] if halo else [])
led('LED_2020_dark',(.80,.80,.74)); led('LED_2020_lit_orange',(1,.44,.06),(.90,.30,.02)); led('LED_2020_lit_white',(.93,.96,1),(.70,.78,.95)); led('LED_2020_lit_dim',(.50,.17,.02))
# ブザー（9 x 9 x 1.9、まん中に音の穴）と、1812 のヒューズ
save('Buzzer_CPT-9019S',box(-4.5,-4.5,.1,4.5,4.5,1.9,DARK),lathe([(1.0,1.9),(1.0,1.91),(.01,1.91)],(.01,.01,.012),32),*[box(s*4.2-.8,-1.8,0,s*4.2+.8,1.8,.3,METAL) for s in(-1,1)])
save('Fuse_1812',box(-1.7,-1.6,.02,1.7,1.6,.75,(.10,.32,.20)),*[box(s*2.0-.3,-1.6,0,s*2.0+.3,1.6,.78,METAL) for s in(-1,1)])
for n,c in(('LED_0603_green',(.35,.62,.40)),('LED_0603_lit_green',(.25,1,.45))): save(n,box(-.8,-.4,0,.8,.4,.3,(.95,.93,.88)),box(-.5,-.4,.3,.5,.4,.65,c,c if 'lit' in n else None),*[box(s*.8-.2*(s>0),-.4,0,s*.8+.2*(s<0),.4,.31,(.85,.75,.45)) for s in(-1,1)])
if __name__=='__main__': print(sorted(os.listdir(OUT)))
