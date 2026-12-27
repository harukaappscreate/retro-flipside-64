# 記号と足形。標準のものも全部写しを持つ（KiCad の版が変わっても同じに見えるように）。ボタンと LED は立体を自作
import os, shutil, copy
from sexp import *
import libinfo, design as d
OUT='../lib/'; PT=OUT+'ReversiParts.pretty/'; shutil.rmtree(PT,ignore_errors=True); os.makedirs(PT); S=Sym; N='from_my_earlier_boards/'
own=[]
for l,n in d.SRC_SYM:
    q=copy.deepcopy(libinfo.resolve(l,n))
    for p in find(q,'property'):
        if p[1]=='Footprint' and p[2]: p[2]='ReversiParts:'+p[2].split(':')[-1]
    own.append(q)
open(OUT+'ReversiParts.kicad_sym','w').write(dump([S('kicad_symbol_lib'),[S('version'),S('20220914')],[S('generator'),S('kicad_symbol_editor')],*own])+'\n')
M=lambda n,z=0:[S('model'),'${KIPRJMOD}/lib/ReversiParts.3dshapes/'+n+'.wrl',[S('offset'),[S('xyz'),0,0,z]],[S('scale'),[S('xyz'),1,1,1]],[S('rotate'),[S('xyz'),0,0,0]]]
ismodel=lambda x:isinstance(x,list) and x and x[0]=='model'
def take(l,n,new=None,models=None,nosilk=False,src=None,descr=None):
    q=parse(open(src or f'/usr/share/kicad/footprints/{l}.pretty/{n}.kicad_mod').read())[0]; q[1]=new or n
    if nosilk: q=[x for x in q if not(isinstance(x,list) and x and str(x[0]).startswith('fp_') and x[0]!='fp_text' and find1(x,'layer')[1]=='F.SilkS')]
    if models is not None: q=[x for x in q if not ismodel(x)]+models
    if descr: find1(q,'descr')[1]=descr
    for x in q:               # PCBWay の印刷の線は 0.15 mm 以上。KiCad の標準は 0.12 mm なので太くする
        if isinstance(x,list) and x and str(x[0]).startswith('fp_') and x[0]!='fp_text' and find1(x,'layer')[1]=='F.SilkS':
            w=find1(find1(x,'stroke'),'width') if find1(x,'stroke') else find1(x,'width')
            if w and 0<float(w[1])<.15: w[1]=.15
    open(PT+(new or n)+'.kicad_mod','w').write(dump(q)+'\n')
OWN={'SW_PTS645Sx43SMTR92':lambda:take('Button_Switch_SMD','SW_SPST_PTS645',new='SW_PTS645Sx43SMTR92',models=[M('Button_PTS645_4.3mm')],nosilk=True,descr='C&K PTS645SL43SMTR92 LFS (1.3 N, black) or PTS645SM43SMTR92 LFS (1.6 N, blue), 6 x 6 x 4.3 mm. Pads 9.5 x 5.8 outside, 6.4 x 3.2 inside. The two pads on one line are joined inside the button'),
 'LED_WS2812B-2020-V6':lambda:take('LED_SMD','LED_WS2812B-2020_PLCC4_2.0x2.0mm',new='LED_WS2812B-2020-V6',models=[M('LED_2020_dark')],nosilk=True),
 'LED_0603_lamp':lambda:take('LED_SMD','LED_0603_1608Metric',new='LED_0603_lamp',models=[M('LED_0603_green')]),
 'ESP32-S3-WROOM-1_no_radio':lambda:take('','ESP32-S3-WROOM-1_no_radio',src=N+'ESP32-S3-WROOM-1_no_radio.kicad_mod')}
for f in d.SRC_FP:
    l,n=f.split(':')
    if l=='ReversiParts': OWN[n]()
    else: take(l,n,models={'Buzzer_CUI_CPT-9019S-SMT':[M('Buzzer_CPT-9019S')],'Fuse_1812_4532Metric':[M('Fuse_1812')]}.get(n))
_t=PT+'TestPoint_Pad_D1.5mm.kicad_mod'; _e=parse(open(_t).read())[0]
for x in _e:
    if isinstance(x,list) and x and x[0]=='fp_circle' and find1(x,'layer')[1]=='F.SilkS': find1(x,'end')[1:]=[0,1.1]      # レジストの窓から 0.15 mm 以上はなす
open(_t,'w').write(dump(_e)+'\n')
_p=PT+'ESP32-S3-WROOM-1_no_radio.kicad_mod'; _e=[x for x in parse(open(_p).read())[0] if not(isinstance(x,list) and x and x[0]=='zone')]; open(_p,'w').write(dump(_e)+'\n')
open('../sym-lib-table','w').write('(sym_lib_table\n  (version 7)\n  (lib (name "ReversiParts")(type "KiCad")(uri "${KIPRJMOD}/lib/ReversiParts.kicad_sym")(options "")(descr "%s"))\n)\n'%d.TITLE)
open('../fp-lib-table','w').write('(fp_lib_table\n  (version 7)\n  (lib (name "ReversiParts")(type "KiCad")(uri "${KIPRJMOD}/lib/ReversiParts.pretty")(options "")(descr "%s"))\n)\n'%d.TITLE)
print(len(os.listdir(PT)),'足形',len(own),'記号')
