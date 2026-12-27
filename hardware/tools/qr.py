# 裏の QR。区切りの入った中身（base36.4 が作る segments.json）から、同じ QR を作る。1 = 暗いマス
import json, os, qrcodegen as qg
HERE=os.path.dirname(os.path.abspath(__file__)); WHICH='reversi_board'
def segments(which=WHICH): return json.load(open(f'{HERE}/../../qr/{which}.segments.json'))
def url(which=WHICH): return ''.join(s['data'] for s in segments(which))
def matrix(which=WHICH):
    f={'alphanumeric':qg.QrSegment.make_alphanumeric,'byte':lambda t:qg.QrSegment.make_bytes(t.encode()),'numeric':qg.QrSegment.make_numeric}
    q=qg.QrCode.encode_segments([f[s['mode']](s['data']) for s in segments(which)],qg.QrCode.Ecc.LOW,1,40,-1,False); n=q.get_size()
    return [[int(q.get_module(x,y)) for x in range(n)] for y in range(n)]
MOD=.58; SHRINK=.05; QUIET=4
def white():              # 刷る白い形（裏から見た向き、QR の中心が 0,0）。暗いマスは刷らない
    from shapely.geometry import box; from shapely.ops import unary_union
    m=matrix(); n=len(m); h=(n/2+QUIET)*MOD; o=[]; at=lambda i:(i-n/2)*MOD
    for y in range(-QUIET,n+QUIET):
        x=-QUIET
        while x<n+QUIET:
            d=lambda x:0<=y<n and 0<=x<n and m[y][x]
            if d(x): x+=1; continue
            e=x
            while e<n+QUIET and not d(e): e+=1
            o.append(box(at(x),at(y),at(e),at(y+1))); x=e
    return unary_union(o).buffer(-SHRINK,join_style=2),h,n
if __name__=='__main__': w,h,n=white(); print(WHICH,'QR',n,'マス、1 マス',MOD,'mm、余白込み %.2f mm、白い形 %d'%(2*h,len(getattr(w,'geoms',[w]))),'URL',len(url()),'文字')
