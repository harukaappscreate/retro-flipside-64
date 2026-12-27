# できあがった裏の印刷のガーバーを絵にして、QR を読む。URL の全部の文字が元と同じか、鏡に映った向きでないか
import subprocess, sys, glob, cv2, numpy as np, qr, design as d
g=glob.glob('../manufacturing/gerber/*-B_Silkscreen.gbo')[0]; DPI=int(sys.argv[1]) if len(sys.argv)>1 else 900
subprocess.run(['gerbv','-x','png','-D',str(DPI),'-a','-B','0','-b','#000000','-f','#ffffff','-o','/tmp/bs.png',g],capture_output=True)
im=cv2.imread('/tmp/bs.png',0); print('ガーバーの絵（表から見た向き）',im.shape); back=im[:,::-1]        # 裏返して見た向き
G=np.array([58,92,22],float); W=np.array([232,236,236],float); a=back[...,None]/255.; col=(G*(1-a)+W*a).astype('uint8'); cv2.imwrite('/tmp/back_print.png',col)   # 緑の地に白
want=qr.url()
def zb(i):
    from pyzbar import pyzbar
    return [r.data.decode('latin1') for r in pyzbar.decode(i,symbols=[pyzbar.ZBarSymbol.QRCODE])]
def cv(i): t,_,_=cv2.QRCodeDetectorAruco().detectAndDecode(i); return [t] if t else []
def zx(i):
    import zxingcpp; return [r.text for r in zxingcpp.read_barcodes(i,try_invert=False)]
n_=qr.MOD/25.4*DPI
for name,f in(('ZBar',zb),('ZXing',zx),('OpenCV',cv)):
    for lab,i in(('裏から見た絵',col),('同じ絵を 1/3 に縮めた',cv2.resize(col,None,fx=1/3,fy=1/3,interpolation=cv2.INTER_AREA))):
        try: r=f(i)
        except Exception as e: r=[]; print(name,e)
        print(name,lab,'読めた数',len(r),'URL が全部の文字まで同じ' if r and r[0]==want else 'ちがう')
# 向き：3 つの大きな四角が、裏から見て左上・右上・左下にあるか（鏡なら右下にも来る）
m=qr.matrix(); n=len(m); px=lambda mm:mm/25.4*DPI; ys,xs=np.where(back>128); 
qx,qy=(qr.QUIET+n/2)*qr.MOD,0
def at(X,Y): return back[int(oy+px(Y)),int(ox+px(X))]>128      # 板の左上が原点（裏から見て）
E=cv2.imread('/tmp/bs.png',0); bx=[]
big=max(cv2.connectedComponentsWithStats((back>128).astype('uint8'))[2][1:],key=lambda s:s[2]); ox=big[0]-px(d.BW-d.QC[0]-qx+qr.SHRINK); oy=big[1]-px(d.QC[1]-qx+qr.SHRINK)
bad=0
for y in range(n):
    for x in range(n): bad+=at(d.BW-d.QC[0]+(x-n/2+.5)*qr.MOD,d.QC[1]+(y-n/2+.5)*qr.MOD)==bool(m[y][x])
print('マスごとに比べた：違うマス',bad,'/',n*n)
