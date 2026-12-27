# 3D の絵のためだけの写し：対局の途中（gen: 裏の QR のゲームを LV2 で動かした局面、YOU の番）の光。作る基板はもとのファイルの方
import pcbnew, re, os, shutil, design as d
P='../'; N=d.NAME; POS=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'example_position.txt')).read().split()
MOD={'1':'orange','2':'white','*':'dim'}
s=open(P+N+'.kicad_pcb').read(); want={f'D{(r+1)*10+c+1}':'LED_2020_lit_'+MOD[POS[r][c]] for r in range(8) for c in range(8) if POS[r][c] in MOD}; want['D1']='LED_2020_lit_orange'; want['D902']='LED_0603_lit_green'
n=0
def one(m):
    global n
    t=m[0]; r=re.search(r'\(fp_text reference "([^"]+)"',t)
    if r and r[1] in want: t,k=re.subn(r'(ReversiParts\.3dshapes/)(LED_2020_dark|LED_0603_green)',r'\1'+want[r[1]],t); n+=k
    return t
s=re.sub(r'\n  \(footprint ".*?(?=\n  \(footprint "|\n  \(gr_|\n  \(segment )',one,s,flags=re.S); open(P+N+'_lit.kicad_pcb','w').write(s); shutil.copy(P+N+'.kicad_pro',P+N+'_lit.kicad_pro'); print('光る LED',n,'/',len(want))
