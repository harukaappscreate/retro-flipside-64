# 白い印刷。表は盤の線と文字、裏は QR と説明
INK=[]; INKB=[]
def T(s,x,y,h,anchor='c'): INK.append(dots(s,x,y,h,anchor))
def TB(s,x,y,h,anchor='c'): INKB.append(dots(s,x,y,h,anchor,True))
X0_,Y0_,X1_,Y1_=6.0,31.5,102.0,127.5
for i in range(1,8): line(X0_+12*i,Y0_,X0_+12*i,Y1_,FS,.2); line(X0_,Y0_+12*i,X1_,Y0_+12*i,FS,.2)
O_=.07; xa,ya,xb,yb=X0_-O_,Y0_-O_,X1_+O_,Y1_+O_      # 外わくは 0.07 mm 外へ。1 段目の抵抗の印刷から 0.13 mm より広くはなす
for l in((xa,ya,xb,ya),(xb,ya,xb,yb),(xb,yb,xa,yb),(xa,yb,xa,ya)): line(*l,FS,.35)
for x in(30,78):
    for y in(55.5,103.5): disc(x,y,.7)
for c in range(8): T(design.COL[c],design.cx(c),29.3,1.5)
for r_ in range(8): T(str(r_+1),2.9,design.cy(r_)-2.35,1.7)
T('YOU',88,3.6,1.5); T('CPU',95.4,3.6,1.5)
for s,x in(('NEW',72),('LEVEL',84),('SOUND',96)): T(s,x,15.8,1.6)
T('HOLD',72,25.6,1.1); T('1 2 3 2P',84,25.6,1.1); T('ON OFF',96,25.6,1.1)
T('BOOT',44,9.5,1.1); T('EN',64,9.5,1.1); T('5V OK',46.6,15.1,1.1)
for p in place.PARTS:
    if p['kind']=='TP': T(p['value'].replace('UART_','').replace('5V0','5V'),*((p['pos'][0]+1.5,p['pos'][1]-.55) if p['pos'][0]<20 else (p['pos'][0],p['pos'][1]+1.3)),1.1,'l' if p['pos'][0]<20 else 'c')
T(design.TITLE,54,129.3,2.9); T('PRESS A BLINKING SQUARE',54,133.9,1.6)
for g in INK: geo(g,FS)
# 裏：QR。白い形だけを刷る。裏から見て正しい向き＝表から見た座標では左右を入れ替えて置く
QW,QH,QN=qr.white(); QF=affinity.translate(affinity.scale(QW,-1,1,origin=(0,0)),*design.QC)
nq=0      # 大きな 1 つの形にすると切れ目だらけになるので、12 x 12 に分け、つなぎ目は 0.1 mm 重ねる（重ねるのは白い所だけ）
qx,qy=design.QC; st=2*QH/12
for i in range(12):
    for j in range(12): nq+=geo(QF.intersection(sbox(qx-QH+i*st-.05,qy-QH+j*st-.05,qx-QH+(i+1)*st+.05,qy-QH+(j+1)*st+.05)),BS)
print('QR の白い形',nq)
TB('NO POWER? SCAN ME',54,8.9,3.9)
for k,s in enumerate(('YOU ARE ORANGE. THE BOARD IS WHITE. PRESS A BLINKING SQUARE.','WHITE LIGHTS BETWEEN TWO OF YOURS TURN ORANGE, IN ANY DIRECTION.','NO SQUARE TO PRESS: YOU PASS. MOST LIGHTS AT THE END WINS.','HOLD NEW TO START AGAIN. LEVEL: 1, 2, 3 OR TWO PLAYERS.')): TB(s,54,14.9+k*2.35,1.2)
TB('THE CODE BELOW HOLDS THE SAME GAME FOR YOUR PHONE.',54,25.6,1.2); TB('IT NEEDS THE INTERNET FOR ITS PLAYER, PLAYLOAD.',54,27.95,1.2)
t=pcbnew.PCB_TEXT(b); t.SetText('WayWayWay'); t.SetLayer(BS); t.SetMirrored(True); t.SetTextSize(VECTOR2I(MM(1.3),MM(1.3))); t.SetTextThickness(MM(.18)); t.SetPosition(V(54,130.1)); b.Add(t)      # PCBWay が製造番号をここへ入れる
TB(f'{design.TITLE}  REV {design.REV}  2026  MIT  GITHUB.COM/HARUKAAPPSCREATE',54,132.2,1.1); TB('QR CODE IS A REGISTERED TRADEMARK OF DENSO WAVE INCORPORATED',54,134.6,1.1)
for g in INKB: geo(g,BS)
