"""L (CTW) vs Akiyama: preto e branco, suave. uso: render.py still t... | render.py a b"""
import sys,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from clips import M,nout
cv2.setNumThreads(1)
D='/tmp/claude-0/s/093883453277/scratchpad/ak/';FD='/tmp/claude-0/s/093883453277/scratchpad/fonts/'
W,H,FPS=1080,1350,60;F4=np.float32;BT=.6005;T0=4.545;TF=T0+31*BT;TEND=25.6;N=int(TEND*FPS)
R=[('intelligence quotient','L'),('emotional quotient','L'),('social quotient','A'),('adversity quotient','L'),('manipulation','L'),('deception','L'),('critical thinking','L'),('reasoning','L'),
   ('planning','L'),('strategy','A'),('deduction','L'),('psychology','A'),('foresight','L'),('observation','L'),('adaptability','L')]
HALF=8
# cenas: (inicio, fim, tipo, rodada)
SC=[(0,T0,'intro',0)]
for i in range(len(R)):SC+=[(T0+2*i*BT,T0+(2*i+1)*BT,'cat',i),(T0+(2*i+1)*BT,T0+(2*i+2)*BT,'win',i)]
SC+=[(T0+30*BT,TF,'cat',15),(TF,TEND,'final',0)]
yy,xx=np.mgrid[0:H,0:W].astype(F4)
def sm(x):x=min(1.,max(0.,x));return x*x*(3-2*x)
def blur(a,sx,sy=None):
    sy=sx if sy is None else sy;k=max(1,int(min(sx,sy)/2.5));h,w=a.shape[:2]
    if k==1:return cv2.GaussianBlur(a,(0,0),sigmaX=max(sx,.01),sigmaY=max(sy,.01))
    return cv2.resize(cv2.GaussianBlur(cv2.resize(a,(w//k,h//k),interpolation=3),(0,0),sigmaX=sx/k,sigmaY=sy/k),(w,h))
VIG=np.clip(1.12-.95*(((xx-W/2)/(W*.66))**2+((yy-H/2)/(H*.62))**2)**1.3*.62,0,1)
GR=[np.random.default_rng(k).normal(0,1,(H//2,W//2)).astype(F4) for k in range(8)]
GR=[cv2.resize(g,(W,H)) for g in GR]
def grade(x,g,lo=.06,ga=1.25):
    l=x.astype(F4)@np.array([.114,.587,.299],F4)/255*g
    l=np.clip((l-lo)/(1-lo),0,1.3)**ga;l=np.minimum(l,1);return l*.35+l*l*(3-2*l)*.62
G={'a_intro':.80,'l_intro':1.25,'a_cat1':.68,'l_cat1':1.05,'a_cat2':1.0,'l_cat2':1.35,'a_win':.85,'l_win1':1.25,'l_win2':.98}
@lru_cache(12)
def clip(n,k):return cv2.imread(D+f'i/{n}_{min(k,nout(M[n])-1):03d}.jpg')
SEAM=np.clip(np.abs(yy-675)/150,0,1);SEAM=.30+.70*SEAM*SEAM*(3-2*SEAM)
@lru_cache(4)
def plate(kind,r,k):
    """imagem P&B da cena, sem camera"""
    if kind in('intro','cat'):
        h='intro' if kind=='intro' else('cat1' if r<HALF else 'cat2')
        t,b=(grade(clip(s+h,k),G[s+h],*((.40,1.5) if s+h=='a_cat2' else ())) for s in('a_','l_'));p=np.vstack([t[:675],b[:675]])
        return p*SEAM*(1 if kind=='intro' else .92)
    n='a_win' if R[r][1]=='A' else('l_win1' if r<HALF else 'l_win2')
    g=grade(clip(n,k),G[n])
    if n=='l_win1':                                                 # fundo ja e preto: afasta o rosto e some com a borda
        e=np.minimum(np.minimum(xx,W-1-xx),np.minimum(yy*1.5,H-1-yy))/90;g=cv2.warpAffine(g*np.clip(e,0,1)*np.clip((yy-88)/40,0,1),np.array([[.84,0,W*.08],[0,.84,H*.10]],F4),(W,H))
    return g*(1-.35*np.exp(-((yy-805)/110)**2))
_f=None
def finalplate():
    global _f
    if _f is None:
        s=cv2.imread(D+'i/l_final_000.jpg').astype(F4)/255
        red=np.clip((s[...,2]-np.maximum(s[...,0],s[...,1])-.10)/.22,0,1);red=blur(red,1.)
        l=grade(s*255,1.05,.10,1.35)*(.40+.60*np.clip((1000-yy)/420,0,1));_f=(l*(1-red),np.clip(red*1.25,0,1))
    return _f
# ---------- camera ----------
def zoom(u,d,kind):
    """escala em log: entra desacelerando, deriva devagar e acelera na saida"""
    e=.17;x=max(0.,(u-(d-e))/e)
    if kind=='intro':return .02+.018*u
    if kind=='final':return .14*(1-np.exp(-u/.16))+.022*u
    return .012+.115*(1-np.exp(-u/.085))+.045*u/d+.36*x**3
def slide(u,d,kind,r):
    """deslize horizontal: so no fim da intro e na virada da metade"""
    s=0.
    if kind=='intro' or(kind=='win' and r==HALF-1):s-=1.15*W*max(0.,(u-(d-.20))/.20)**3
    if kind=='cat' and r in(0,HALF):s+=.55*W*np.exp(-u/.055)
    return s
def mat(t,sc):
    a,b,k,r=sc;u,d=t-a,b-a;z=np.exp(zoom(u,d,k))
    cx=W/2+7*np.sin(t*1.10)+4*np.sin(t*2.3+1);cy=H/2+8*np.sin(t*.95+.6)
    M_=cv2.getRotationMatrix2D((W/2,H/2),.35*np.sin(t*.8),z*1.02);M_[0,2]+=cx-W/2+slide(u,d,k,r);M_[1,2]+=cy-H/2;return M_
def moved(im,t,sc,sh=1.35/60):
    ts=lambda q:max(sc[0],min(sc[1]-1e-4,t+(q-.5)*sh));A,B=mat(ts(0),sc),mat(ts(1),sc);c=np.array([[0,0,1],[W,0,1],[0,H,1],[W,H,1]],F4).T
    n=int(np.clip(np.abs(A@c-B@c).max()/5,1,22))
    o=0
    for i in range(n):o=o+cv2.warpAffine(im,mat(ts((i+.5)/n),sc).astype(F4),(W,H),flags=1,borderMode=cv2.BORDER_REFLECT)
    return o/n
# ---------- texto ----------
@lru_cache(None)
def font(f,s):return ImageFont.truetype(FD+f+'.ttf',s)
@lru_cache(None)
def adv(f,s,tx):F=font(f,s);return [F.getlength(tx[:i]) for i in range(len(tx)+1)]
def text(tx,f,s,y,k,cx=W/2):
    """letra por letra com espacamento k (<1 = apertado); posicao fracionada via 3x em x"""
    F=font(f,s);a=adv(f,s,tx);w=a[-1]*k;im=Image.new('L',(W*2,int(s*1.7)),0);d=ImageDraw.Draw(im);G2=font(f,s*2)
    im=Image.new('L',(W*2,int(s*3.4)),0);d=ImageDraw.Draw(im)
    for c,p in zip(tx,a):
        q=Image.new('L',im.size,0) if k<.97 else None;xy=(2*(cx-w/2+p*k),s*1.7)
        if q is None:d.text(xy,c,255,font=G2,anchor='ls')
        else:
            ImageDraw.Draw(q).text(xy,c,255,font=G2,anchor='ls');im.paste(255,(0,0),q)
    m=cv2.resize(np.asarray(im),(W,int(s*1.7)),interpolation=3).astype(F4)/255
    o=np.zeros((H,W),F4);y0=int(y-s*.85);y1=min(H,y0+m.shape[0]);o[y0:y1]=m[:y1-y0]
    return cv2.warpAffine(o,np.array([[1,0,0],[0,1,y-s*.85-y0]],F4),(W,H)) if y!=int(y) else o
def lines(L,u,d,t,sc):
    """abre o espacamento, foca e depois acompanha um pouco a camera"""
    e=1-np.exp(-u/.075);k=.70+.30*e+.05*min(1,u/max(d,.6));o=np.zeros((H,W),F4)
    for tx,f,s,y,a in L:o=np.maximum(o,a*text(tx,f,s,y,k))
    bx=16*np.exp(-u/.055)
    if bx>.4:o=blur(o,bx,.5)
    return o
def rain(t):
    o=np.zeros((H//2,W//2),np.uint8);g=np.random.default_rng(5)
    for _ in range(95):
        x,ph,v,l,b=g.uniform(-40,W/2),g.uniform(),g.uniform(1.5,2.6),g.uniform(22,64),g.uniform(35,130);y=((ph+t*v)%1)*(H/2+140)-70;x=x+y*.05
        cv2.line(o,(int(x*16),int(y*16)),(int((x+l*.05)*16),int((y+l)*16)),float(b),1,cv2.LINE_AA,4)
    return blur(cv2.resize(o,(W,H)).astype(F4)/255,.8)
def frame(i):
    t=(i+.5)/FPS;j=max(q for q,s in enumerate(SC) if s[0]<=t);sc=SC[j];a,b,k,r=sc;u,d=t-a,b-a;red=None
    if k=='final':
        l,rd=finalplate();l=moved(l,t,sc);red=moved(rd,t,sc);l=l+rain(t)*.42*(1-.5*l)
        L=[('L LAWLIET','ab',148,1075,1.),("“the world's greatest detective”",'it',47,945,.88),('Low diff (+)','it',50,1138,.80),('13 - 3','it',36,1190,.55)]
    elif k=='intro':
        l=moved(plate(k,0,int(u*60)),t,sc)
        L=[('manga','it',38,545,.72),('Akiyama Shinichi','it',52,598,.95),('VERSUS','ab',112,701,1.),('L Lawliet','it',52,764,.95),('L: change the WorLd','it',38,812,.72)]
    elif k=='cat':
        l=moved(plate(k,r,int(u*60)),t,sc);L=[((R[r][0] if r<15 else 'overall'),'it',74,697,1.)]
    else:
        l=moved(plate(k,r,int(u*60)),t,sc);w=R[r][1];q=[x[1] for x in R[:r+1]]
        L=[('“the genius swindler”' if w=='A' else '“the greatest detective”','it',80,820,1.),(f"Akiyama  {q.count('A')} - {q.count('L')}  L",'it',38,888,.72)]
    # foco: entra levemente desfocado, sai derretendo
    f=0. if k=='intro' else 9*np.exp(-u/.05)
    if f>.5:l=blur(l,f)
    bl=blur(l,26);l=l+.30*bl*(1-l)                                   # halo leve
    if k in('cat','win'):l=l*(1+.38*np.exp(-u/.13))
    if k=='final':l=l*(1+.55*np.exp(-u/.22))
    l=l*VIG
    if k=='intro':                                                  # revela em circulo, como luz acendendo
        g=sm((t-.35)/1.5);rr=np.hypot((xx-W/2)/1.0,(yy-H/2)/1.15);l=l*np.clip((g*1150-rr)/420+.0,0,1)*(.96+.04*np.sin(t*5))
    tx=lines(L,u-(.35 if k=='intro' else 0) if k!='intro' else max(0,t-.45),d,t,sc)
    if k=='intro':tx=tx*sm((t-.40)/.7)
    if k!='intro' or u>d-.25:                                        # texto segue a camera na saida
        zt=np.exp((zoom(u,d,k)-.16)*.55) if k in('cat','win') else 1.
        if k=='final':zt=1+.012*u
        A=np.array([[zt,0,W/2*(1-zt)+slide(u,d,k,r)],[0,zt,(740 if k=='win' else 675)*(1-zt)]],F4);tx=cv2.warpAffine(tx,A,(W,H),flags=1)
        v=abs(zoom(u+.008,d,k)-zoom(u-.008,d,k))*300 if k in('cat','win') else 0
        sv=abs(slide(u+.008,d,k,r)-slide(u-.008,d,k,r))
        if v+sv>3:tx=blur(tx,min(60,.35*v+.4*sv),.6+.04*v)
    sh=blur(tx,13);l=l*(1-.62*np.clip(sh*1.5,0,1));l=l+.34*blur(tx,17)
    l=l*(1-tx)+tx*.95
    g=GR[(i//2)%8];l=l+g*(.011+.020*np.clip(l,0,.5))
    rg=np.random.default_rng(i//3)                                   # poeira e risco de filme, raros
    if rg.random()<.30:l[:,int(rg.integers(60,W-60))]+=.10
    for _ in range(int(rg.integers(0,3))):cv2.circle(l,(int(rg.integers(0,W)),int(rg.integers(0,H))),1,.55,-1,cv2.LINE_AA)
    ca=1.6+5*(np.exp(-u/.06) if k!='intro' else 0)                   # separacao de cor discreta
    S=lambda q:cv2.warpAffine(l,np.array([[1,0,q],[0,1,0]],F4),(W,H),borderMode=cv2.BORDER_REPLICATE)
    x=np.stack([S(-ca),l,S(ca)],-1);L0=np.clip(1-l,0,1)[...,None]
    x=x*np.array([1.03,.985,1.0],F4)+L0*L0*np.array([.020,.008,.012],F4)
    if red is not None:q=(red*VIG*(1-tx))[...,None];x=x*(1-q)+q*np.array([.10,.08,.80],F4)
    x=x*sm((t-.15)/.6)*(1-sm((t-24.75)/.75))
    return np.clip(x*255+.5,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='still':
        from multiprocessing import Pool
        with Pool(4) as p:I=p.map(frame,[int(float(t)*60) for t in sys.argv[2:]])
        I=[cv2.resize(x,(432,540),interpolation=3) for x in I]
        while len(I)%5:I.append(I[0]*0)
        cv2.imwrite(D+'st.png',np.vstack([np.hstack(I[q:q+5]) for q in range(0,len(I),5)]))
    else:
        a,b=int(sys.argv[1]),min(N,int(sys.argv[2]))
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','13','-threads','1',D+f'part_{a:05d}.mkv'],stdin=subprocess.PIPE)
        for i in range(a,b):p.stdin.write(frame(i).tobytes())
        p.stdin.close();sys.exit(p.wait())
