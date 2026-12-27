# 向きを間違えると動かない部品を、できあがった基板のファイルから確かめる（座標は表から見た mm）
import pcbnew, design as d; b=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); T=pcbnew.ToMM; F={f.GetReference():f for f in b.GetFootprints()}
def P(r,n): return [(round(T(a.GetPosition().x)-50,2),round(T(a.GetPosition().y)-40,2),a.GetNetname(),a.IsOnLayer(pcbnew.F_Cu),a.IsOnLayer(pcbnew.B_Cu)) for a in F[r].Pads() if a.GetNumber()==str(n)]
ng=0
def ok(s,c):
    global ng; ng+=not c; print('OK ' if c else 'NG ',s)
n=lambda r,k:P(r,k)[0]
ok('部品は全部、表にある',not any(f.IsFlipped() for f in F.values()))
v=[a for k in('A5','B5','A6','A7') for a in P('J1',k)]; sh=P('J1','S1'); ok('USB-C：差し込み口が上の縁（y=0）を向く。端子が内側',min(a[1] for a in v)>max(s[1] for s in sh)-.7 and min(s[1] for s in sh)<4)
ok('USB-C の D+ は A6 と B6、D- は A7 と B7',{P('J1',k)[0][2] for k in('A6','B6')}=={'USB_DP'} and {P('J1',k)[0][2] for k in('A7','B7')}=={'USB_DM'})
ok('CC1 と CC2 は、別々の 5.1k で GND へ',{n('R101',1)[2],n('R102',1)[2]}=={'CC1','CC2'} and n('R101',2)[2]==n('R102',2)[2]=='GND')
ok('保護のダイオード D901：1（カソード）が 5V0',n('D901',1)[2]=='5V0' and n('D901',2)[2]=='GND'); ok('電源のランプ D902：1（カソード）が GND',n('D902',1)[2]=='GND')
ok('3.3 V：AP2112K の 1・3 が 5V0、2 が GND、5 が 3V3',[n('U2',k)[2] for k in(1,2,3,5)]==['5V0','GND','5V0','3V3'])
ok('74AHCT1G125：1（OE）GND、2（A）LED_DATA、3 GND、4（Y）LED_BUF、5 5V0',[n('U4',k)[2] for k in(1,2,3,4,5)]==['GND','LED_DATA','GND','LED_BUF','5V0'])
bad=0
for r in range(8):
    for c in range(8):
        k=(r+1)*10+c+1; x,y=d.cx(c),d.cy(r); a,z=P(f'SW{k}',1),P(f'SW{k}',2)
        bad+=not(len(a)==len(z)==2 and {(round(q[0]-x,2),round(q[1]-y,2)) for q in a}=={(-3.98,-3.75),(3.98,-3.75)} and {(round(q[0]-x,2),round(q[1]-y,2)) for q in z}=={(-3.98,.75),(3.98,.75)} and all(q[2]==d.key(r,c) for q in a) and all(q[2]=='GND' for q in z))
ok('盤のボタン 64 個：上の 2 枚が鍵の線、下の 2 枚が GND（横の 2 枚が中でつながっている物に合う）',bad==0); bad=0
for r in range(8):
    for c in range(8):
        k=2+r*8+c; t=f'D{(r+1)*10+c+1}'; x,y=d.cx(c),d.cy(r); g=lambda q:(round(n(t,q)[0]-x,2),round(n(t,q)[1]-y,2))
        bad+=not(g(3) in((-.92,2.75),(-.91,2.75)) and g(1) in((.92,3.85),(.91,3.85)) and n(t,3)[2]==f'LED{k}' and n(t,1)[2]==(f'LED{k+1}' if k<65 else '') and n(t,2)[2]=='GND' and n(t,4)[2]=='5V0')
ok('LED 64 個：DI が左上、DO が右下。左から右へ、行の終わりから次の行の左端へ',bad==0)
ok('LED の先頭は YOU、次が CPU',n('D1',3)[2]=='LED0' and n('D1',1)[2]=='LED1'==n('D2',3)[2] and n('D2',1)[2]=='LED2'==n('D11',3)[2])
def ohm(v): return float(v[:-1])*1000 if v[-1]=='k' else float(v[:-1])
R={p['ref']:p for p in d.PARTS}; mv=[]; s=0
for c in range(8): mv.append(3300*s/(s+6800)); s+=ohm(d.LADDER[c+1]) if c<7 else 0
ok('はしごの電圧（計算）'+' '.join('%.0f'%v for v in mv)+' mV。となりとの差は最小 %.0f mV'%min(b_-a for a,b_ in zip(mv,mv[1:])),min(b_-a for a,b_ in zip(mv,mv[1:]))>150)
ok('GPIO 46 は下へ引く。3.3 V へ引く抵抗が GPIO 0・3・45・46 の線にない（BOOT は除く）',any(set(p['pins'].values())=={'LED_DATA','GND'} for p in d.PARTS) and not any(p['kind']=='R' and '3V3' in p['pins'].values() and 'LED_DATA' in p['pins'].values() for p in d.PARTS))
print('NG',ng)
