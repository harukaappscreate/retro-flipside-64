# 製造用ファイル：ガーバー・穴・部品の位置・部品表
import subprocess,os,csv,shutil,glob,zipfile,re,pcbnew
from collections import OrderedDict
import design as d
P='../'; N=d.NAME; O=P+'manufacturing/'; shutil.rmtree(O,ignore_errors=True); os.makedirs(O+'gerber')
r=lambda *a:subprocess.run(['kicad-cli',*a],capture_output=True,text=True)
print(r('pcb','export','gerbers',P+N+'.kicad_pcb','-o',O+'gerber/','-l','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts').stdout[-60:])
r('pcb','export','drill',P+N+'.kicad_pcb','-o',O+'gerber/','--format','excellon','--excellon-separate-th','--generate-map','--map-format','gerberx2')
r('pcb','export','pos',P+N+'.kicad_pcb','-o',O+N+'_positions.csv','--format','csv','--units','mm','--side','both','--exclude-dnp') if 0 else r('pcb','export','pos',P+N+'.kicad_pcb','-o',O+N+'_positions.csv','--format','csv','--units','mm','--side','both')
NOTES={'SW_PTS645Sx43SMTR92':'PTS645SM43SMTR92 LFS also fits: 1.6 N instead of 1.3 N, blue instead of black, much more in stock',
 'LED_WS2812B-2020-V6':'Moisture sensitive (MSL 5a): place within 24 hours after the bag is opened. If it cannot be bought: Adafruit 4684 (WS2812B-2020, 10 in a bag, DigiKey) has the same pads'}
SRC={r['MPN']:r['Shop']+' '+r['Link'] for r in csv.DictReader(open('sources.csv'))}      # PCBWay は、店の名前かリンクを部品表に書くと、店を指定できる
MAKER={'USB4105':'GCT','RC0603':'YAGEO','CC0805':'YAGEO','USBLC6':'STMicroelectronics','MF-MSMF':'Bourns','SMF5':'Littelfuse','CL':'Samsung Electro-Mechanics','AP2112':'Diodes Incorporated','74AHCT':'Diodes Incorporated','LTST':'Lite-On','ESP32':'Espressif','C0603C':'KEMET','TL3342':'E-Switch','PTS645':'C&K (Littelfuse)','WS2812':'Worldsemi','CPT-':'Same Sky'}
g=OrderedDict()
for p in d.PARTS:
    if p['nobom']: continue
    v='button' if p['kind'] in('KEY','TACT') else p['value']
    g.setdefault((v,p['fp'].split(':')[-1],p['mpn'],p['side']),[]).append(p['ref'])
with open(O+N+'_bom.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['Refs','Qty','Value','Package','Manufacturer','MPN','Side','Source','Notes'])
    for (v,fp,m,s),x in g.items(): w.writerow([' '.join(x),len(x),v,fp,next(q for k,q in MAKER.items() if m.startswith(k)),m,'bottom' if s=='B' else 'top',SRC[m],NOTES.get(fp,'')])
z=zipfile.ZipFile(O+N+'_gerbers.zip','w',zipfile.ZIP_DEFLATED); [z.write(x,os.path.basename(x)) for x in sorted(glob.glob(O+'gerber/*'))]; z.close()
for x in sorted(glob.glob(O+'**',recursive=True)): 
    if os.path.isfile(x): print(os.path.getsize(x),x[len(O):])
