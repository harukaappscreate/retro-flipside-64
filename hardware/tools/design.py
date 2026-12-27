# 裏に同じゲームの QR を刷るリバーシ基板：部品とつながりの「正」。回路図・配置・点検はすべてここから作る
# 寸法は表から見た mm、左上が 0,0。電源・USB-C・ESP32-S3 は RETRO GIANT 68K（自作）の回路から
import json, os
NAME='retro-flipside-64'; TITLE='RETRO FLIPSIDE 64'; DATE='2026-12-28'; REV='0.1'; L='ReversiParts'
R3='Resistor_SMD:R_0603_1608Metric'; C3='Capacitor_SMD:C_0603_1608Metric'; C8='Capacitor_SMD:C_0805_2012Metric'; C12='Capacitor_SMD:C_1210_3225Metric'
S5='Package_TO_SOT_SMD:SOT-23-5'; S6='Package_TO_SOT_SMD:SOT-23-6'
PARTS=[]; _n={}; _g=['']
def G(t): _g[0]=t
def add(pre,lib,sym,val,fp,pins,block,pos=None,rot=0,side='F',kind=None,mpn='',ref=None,note='',nobom=False,cell=None):
    if not ref: _n[pre]=_n.get(pre,100 if pre in 'RC' else 0)+1; ref=f'{pre}{_n[pre]}'
    PARTS.append(dict(ref=ref,lib=lib,sym=sym,value=val,fp=fp,pins={str(k):v for k,v in pins.items()},block=block,pos=pos,rot=rot,near=None,side=side,kind=kind or pre,mpn=mpn,note=note,nobom=nobom,grp=_g[0],cell=cell)); return ref
RM={'1k':'RC0603FR-071KL','4.7k':'RC0603FR-074K7L','6.8k':'RC0603FR-076K8L','10k':'RC0603FR-0710KL','5.1k':'RC0603FR-075K1L','330R':'RC0603FR-07330RL','220R':'RC0603FR-07220RL'}
CM={'100n':('C0603C104K4RACTU',C3),'1u':('CL10B105KA8NNNC',C3),'10u 10V':('CC0805KRX5R6BB106',C8),'100u 6.3V':('CL32A107MQVNNWE',C12)}
def R(v,a,b,bl,pos,rot=0,ref=None,cell=None): return add('R','Device','R',v,R3,{1:a,2:b},bl,pos,rot,mpn=RM[v],ref=ref,cell=cell)
def C(v,a,bl,pos,rot=0,b='GND',ref=None,cell=None): return add('C','Device','C',v,CM[v][1],{1:a,2:b},bl,pos,rot,mpn=CM[v][0],ref=ref,cell=cell)

# ---- 寸法
BW,BH=108.0,138.0; RAD=3.0; PITCH=12.0; X0,Y0=12.0,38.0
QC=(54.0,80.0); QA=(6.0,32.0,102.0,128.0)              # 裏の QR の中心と、何も置かない範囲
HOLES=((5,5),(103,5),(5,133),(103,133))
cx=lambda c:X0+PITCH*c; cy=lambda r:Y0+PITCH*r
COL='ABCDEFGH'; LADDER=['6.8k','1k','1k','1k','1k','4.7k','4.7k','4.7k']      # A の左から H の左まで
key=lambda r,c:f'K{r+1}{COL[c]}'                         # 鍵の線。A 列の線が、そのまま ADC へ行く
led=lambda k:f'LED{k}'                                   # LED k 番の入口の線（k=0 は抵抗の後）。0 YOU, 1 CPU, 2-65 盤

# ==== 電源 ====
K='PWR'
G('USB-C input (5 V): ESD, PTC and surge protection. The board has no battery')
add('J','Connector','USB_C_Receptacle_USB2.0_16P','USB-C','Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
    {**{a:'GND' for a in('A1','A12','B1','B12','S1')},**{a:'VBUS' for a in('A4','A9','B4','B9')},'A5':'CC1','B5':'CC2','A6':'USB_DP','B6':'USB_DP','A7':'USB_DM','B7':'USB_DM','A8':None,'B8':None},K,pos=(54,3.6),rot=180,kind='USB',mpn='USB4105-GF-A')
R('5.1k','CC1','GND',K,(58.4,10.3)); R('5.1k','CC2','GND',K,(49.6,10.3),180)
add('U','Power_Protection','USBLC6-2SC6','USBLC6-2SC6',S6,{1:'USB_DP',6:'USB_DP',3:'USB_DM',4:'USB_DM',2:'GND',5:'VBUS'},K,pos=(54,12.4),rot=270,kind='IC',mpn='USBLC6-2SC6')
add('F','Device','Polyfuse','PTC 1.1A 16V','Fuse:Fuse_1812_4532Metric',{1:'VBUS',2:'5V0'},K,pos=(60.4,13.9),kind='F',mpn='MF-MSMF110/16X-2')
add('D','Diode','SMF5V0A','SMF5.0A','Diode_SMD:D_SMF',{1:'5V0',2:'GND'},K,pos=(64.4,18.2),rot=270,kind='DP',mpn='SMF5.0A',ref='D901')
C('10u 10V','5V0',K,(61.4,17.6),270); C('100u 6.3V','5V0',K,(62.9,23.4),0)
G('3.3 V for the ESP32-S3 and the key ladders')
add('U','Regulator_Linear','AP2112K-3.3','AP2112K-3.3',S5,{1:'5V0',2:'GND',3:'5V0',4:None,5:'3V3'},K,pos=(54,18.6),rot=180,kind='IC',mpn='AP2112K-3.3TRG1')
C('1u','5V0',K,(57.7,18.6),270); C('10u 10V','3V3',K,(50.2,18.9),270)
G('Power lamp')
add('D','Device','LED','green 0603','ReversiParts:LED_0603_lamp',{2:'PWR_A',1:'GND'},K,pos=(47.2,14.0),rot=180,kind='LAMP',mpn='LTST-C191TGKT',ref='D902'); R('1k','5V0','PWR_A',K,(50.6,14.0),180)

# ==== 頭脳 ====
K='MCU'; S3=(25.0,14.5)
GPIO={0:'BOOT',4:key(0,0),5:key(1,0),6:key(2,0),7:key(3,0),8:key(4,0),9:key(5,0),2:key(6,0),1:key(7,0),10:'BTN_NEW',11:'BTN_LEVEL',12:'BTN_SOUND',17:'BUZ_A',18:'BUZ_B',46:'LED_DATA',
 19:'USB_DM',20:'USB_DP',43:'UART_TX',44:'UART_RX',**{g:None for g in(3,13,14,15,16,21,35,36,37,38,39,40,41,42,45,47,48)}}
S3PIN={4:4,5:5,6:6,7:7,8:15,9:16,10:17,11:18,12:8,13:19,14:20,15:3,16:46,17:9,18:10,19:11,20:12,21:13,22:14,23:21,24:47,25:48,26:45,27:0,28:35,29:36,30:37,31:38,32:39,33:40,34:41,35:42,36:44,37:43,38:2,39:1}
G('ESP32-S3 (GPIO 35-37 are used inside the module by the PSRAM). No radio is used. GPIO 46 must be low at reset: no pull-up')
add('U','RF_Module','ESP32-S3-WROOM-1','ESP32-S3-WROOM-1-N16R8','ReversiParts:ESP32-S3-WROOM-1_no_radio',{1:'GND',40:'GND',41:'GND',2:'3V3',3:'EN',**{p:GPIO[g] for p,g in S3PIN.items()}},K,pos=S3,rot=90,kind='S3',mpn='ESP32-S3-WROOM-1-N16R8')
C('10u 10V','3V3',K,(16.2,27.2),0); C('100n','3V3',K,(20.9,26.2),270)
R('10k','3V3','EN',K,(10.2,24.6),0); C('1u','EN',K,(16.4,29.6),0); R('10k','3V3','BOOT',K,(36.6,2.6),0)
G('BOOT and EN (only to write the first firmware). Test points')
for n,p in(('BOOT',(44,6.2)),('EN',(64,6.2))): add('SW','Switch','SW_Push',n,'Button_Switch_SMD:SW_SPST_TL3342',{1:n,2:'GND'},K,pos=p,kind='TACT',mpn='TL3342F160QG',ref={'BOOT':'SW901','EN':'SW902'}[n])
for i,n in enumerate(('5V0','3V3','GND','UART_TX','UART_RX')): add('TP','Connector','TestPoint',n,'TestPoint:TestPoint_Pad_D1.5mm',{1:n},K,pos=(4.4,11.4+(i-1)*3.4) if i else (67.4,12.6),kind='TP',nobom=True)
G('One capacitor on each ADC line, close to the ESP32-S3')
AC=[((23.6,26.4),270),((25.8,26.4),270),((28.0,26.4),270),((30.2,26.4),270),((33.6,26.4),270),((41.0,20.0),0),((24.2,2.6),0),((18.6,2.6),180)]
for r in range(8): C('100n',key(r,0),K,*AC[r])
G('LED data: 3.3 V to 5 V')
R('10k','LED_DATA','GND',K,(41.0,23.2),0)
add('U','74xGxx','74AHCT1G125','74AHCT1G125',S5,{1:'GND',2:'LED_DATA',3:'GND',4:'LED_BUF',5:'5V0'},K,pos=(56.0,24.4),rot=0,kind='IC',mpn='74AHCT1G125W5-7')
C('100n','5V0',K,(59.25,24.2),270); R('330R','LED_BUF',led(0),K,(52.2,25.0),0)

# ==== 盤の鍵 ====
K='KEYS'; SWF='ReversiParts:SW_PTS645Sx43SMTR92'; SWM='PTS645SL43SMTR92 LFS'
for r in range(8):
    G(f'Row {r+1}: eight keys on one ADC line')
    for c in range(8):
        R(LADDER[c],key(r,c-1) if c else '3V3',key(r,c),K,(cx(c)-4.0,cy(r)-5.65),0,ref=f'R{(r+1)*10+c+1}',cell=(c,r))
        add('SW','Switch','SW_Push',f'{COL[c]}{r+1}',SWF,{1:key(r,c),2:'GND'},K,pos=(cx(c),cy(r)-1.5),kind='KEY',mpn=SWM,ref=f'SW{(r+1)*10+c+1}',cell=(c,r))
# ==== LED ====
K='LEDS'; LF='ReversiParts:LED_WS2812B-2020-V6'; LM='WS2812B-2020-V6'
def lamp(k,pos,rot,ref,cref,cpos,crot,cell):
    add('D','LED','WS2812B-2020',LM,LF,{1:led(k+1) if k<65 else None,2:'GND',3:led(k),4:'5V0'},K,pos=pos,rot=rot,kind='LED',mpn=LM,ref=ref,cell=cell)
    C('100n','5V0',K,cpos,crot,ref=cref,cell=cell)
G('Whose turn: YOU and CPU')
lamp(0,(88,7.6),0,'D1','C1',(88,10.6),180,(0,0)); lamp(1,(95.4,7.6),0,'D2','C2',(95.4,10.6),180,(1,0))
for r in range(8):
    G(f'Row {r+1}: one light under each key, data from left to right')
    for c in range(8):
        n=(r+1)*10+c+1; lamp(2+r*8+c,(cx(c),cy(r)+3.3),180,f'D{n}',f'C{n}',(cx(c)-3.5,cy(r)+3.4),90,(c,r))
G('One 10 uF at the right end of each row')
for r in range(8): C('10u 10V','5V0',K,(105.8,cy(r)+3.0),90,ref=f'C{(r+1)*10+9}')
# ==== 操作のボタンと音 ====
K='PANEL'
G('NEW, LEVEL, SOUND: pressed = low')
for i,(n,x) in enumerate((('NEW',72.0),('LEVEL',84.0),('SOUND',96.0))):
    add('SW','Switch','SW_Push',n,SWF,{1:'BTN_'+n,2:'GND'},K,pos=(x,21.5),kind='KEY',mpn=SWM,ref=f'SW{i+1}')
for i,n in enumerate(('NEW','LEVEL','SOUND')): R('10k','3V3','BTN_'+n,K,((40.4,12.4),(42.4,12.4),(44.4,12.4))[i],90)
G('Piezo sounder, driven from both ends')
R('220R','BUZ_A','BUZ_P',K,(70.4,4.0),90); R('220R','BUZ_B','BUZ_N',K,(70.4,11.2),90)
add('BZ','Device','Buzzer','CPT-9019S-SMT-TR','Buzzer_Beeper:Buzzer_CUI_CPT-9019S-SMT',{1:'BUZ_P',2:'BUZ_N'},K,pos=(77.5,7.6),kind='BZ',mpn='CPT-9019S-SMT-TR')
G('Holes for M3 screws, or rubber feet beside them')
for i,p in enumerate(HOLES): add('H','Mechanical','MountingHole','M3','MountingHole:MountingHole_3.2mm_M3',{},K,pos=p,kind='HOLE',ref=f'H{i+1}',nobom=True)
FID=((8.6,28.2),(103.0,28.0),(94.0,133.0))              # 組み立て機の目印（全部、表）
Z3V3=(.5,.5,52.6,31.1)                                    # 内側 2 層目のうち 3.3 V の範囲。残りは全部 5 V
PREVIA=[(62.0,12.6,'5V0'),(63.1,12.6,'5V0'),(62.0,15.6,'5V0'),(63.1,15.6,'5V0')]     # ヒューズの後の 5 V を、内側の面へ下ろす
PWR_FLAGS=['GND','VBUS','5V0']
# 標準のライブラリのものも、写しを自分のライブラリに持つ
SRC_SYM=sorted({(p['lib'],p['sym']) for p in PARTS}); SRC_FP=sorted({p['fp'] for p in PARTS}|{'Fiducial:Fiducial_1mm_Mask2mm'})
for p in PARTS: p['lib']=L; p['fp']=L+':'+p['fp'].split(':')[1]
Z5F=[(61.5,11.9),(66.0,11.9),(66.0,17.4),(60.3,17.4),(60.3,16.0),(61.5,16.0)]     # 表の、ヒューズの後の 5 V の面
