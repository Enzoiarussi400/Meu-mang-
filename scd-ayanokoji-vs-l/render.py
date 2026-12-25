import cv2,numpy as np,sys,subprocess,functools
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
B='/tmp/claude-0/s/093883453277/scratchpad/';D=B+'w/'
W,H,FPS=1080,1350,60
DROP,BT,END=4.001,.80801,31.60
RED=(1.,.24,.30);ICE=(.50,.80,1.0);WHITE=(1,1,1)   # RGB
R=[("FULL-SCALE IQ","A",1.),("EMOTIONAL INTELLIGENCE","A",.75),("SOCIAL INTELLIGENCE","A",.85),("ADVERSITY CAPACITY","A",.95),("MANIPULATION","A",1.),("DECEPTION","A",.8),("THINKING","A",.7),("REASONING","L",1.2),
("PLANNING","A",1.),("STRATEGY","A",.85),("DEDUCTION","L",1.2),("PSYCHOLOGY","A",.9),("FORESIGHT","A",.75),("SENSORY","A",.7),("ADAPTABILITY","A",.9),("OVERALL","A",1.25)]
# fonte: (arquivo, inicio s, velocidade, x0,y0,largura em fracao, ganho, lado)
M=dict(
 a_intro=('c3.mp4',21.15,.68,.14,.09,.72,1.45,'A'), l_intro=('c5.mp4',.35,.6,.215,.350,.70,1.25,'L'),
 a_cat1=('i1.jpg',0,0,.0,.155,1.,.92,'A'), l_cat1=('c5.mp4',62.15,.9,.03,.350,.86,1.0,'L'),
 a_cat2=('c3.mp4',15.9,.9,.12,.03,.74,1.05,'A'), l_cat2=('c4.mp4',7.85,.7,.06,.0,.86,.86,'L'),
 a_win1a=('i2.jpg',0,0,0,.0,1.,1.1,'A'), a_win1b=('c2.mp4',4.2,.9,.155,.0,.79,1.35,'A'),
 a_win2a=('c3.mp4',28.35,.9,.12,.075,.385,1.35,'A'), a_win2b=('c3.mp4',49.5,.9,.375,.105,.365,1.15,'A'),
 l_win1=('i4.jpg',0,0,.2,0,.8,.74,'L'), l_win2=('i3.jpg',0,0,.09,.03,.80,1.18,'L'),
 a_final=('c1.mp4',6.55,.95,.25,.0,.40,1.2,'A'))
def grade(x,g,side):
    x=np.clip(x.astype(np.float32)/255*g,0,1.2)
    l=x@np.array([.114,.587,.299],np.float32);l=l[...,None]
    x=l+(x-l)*(1.12 if side=='A' else .62)
    x=np.clip(x,0,1);x=x*.45+(x*x*(3-2*x))*.55           # curva S
    sh=(1-l)**2
    tint=np.array([.035,.0,.07] if side=='A' else [.10,.045,.0],np.float32)
    return np.clip(x+sh*tint*.8,0,1)
@functools.lru_cache(64)
def src(name,h,idx):
    f,t0,sp,x0,y0,w,g,side=M[name]
    if f.endswith('jpg'):im=cv2.imread(D+f)
    else:
        c=cap(f);k=int(round((t0)*c.get(5)))+idx
        if state.get(f)!=k:c.set(1,k)
        ok,im=c.read();state[f]=k+1
        assert ok,(name,k)
    ih,iw=im.shape[:2];cw=w*iw;ch=cw*h/W;y=y0*ih
    if ch>ih-y+1:ch=ih-y;cw2=ch*W/h;x0=x0+(cw-cw2)/2/iw;cw=cw2
    im=im[int(y):int(y+ch),int(x0*iw):int(x0*iw+cw)]
    if not f.endswith('jpg'):im=cv2.bilateralFilter(im,5,14,3)
    im=cv2.resize(im,(W,h),interpolation=cv2.INTER_CUBIC)
    im=cv2.addWeighted(im,1.55,cv2.GaussianBlur(im,(0,0),2.2),-.55,0)
    return grade(im,g,side)
caps={};state={}
def cap(f):
    if f not in caps:caps[f]=cv2.VideoCapture(D+f)
    return caps[f]
def pic(name,h,t):
    f,t0,sp=M[name][:3]
    return src(name,h,0 if sp==0 else int(t*sp*30))
@functools.lru_cache(400)
def text(s,size,track,wt,col,glow):
    F=ImageFont.truetype(B+f'fonts/cz{wt}.ttf',size);ws=[F.getlength(c) for c in s];tw=sum(ws)+track*(len(s)-1)
    hh=size*3;m=Image.new('L',(W,hh));d=ImageDraw.Draw(m);x=(W-tw)/2
    for c,w in zip(s,ws):d.text((x,hh/2),c,font=F,fill=255,anchor='lm');x+=w+track
    a=np.asarray(m,np.float32)/255;sh=np.clip(cv2.GaussianBlur(a,(0,0),size*.16)*1.9,0,1)
    gl=cv2.GaussianBlur(a,(0,0),size*.30)*glow
    return a[...,None],sh[...,None],gl[...,None]*np.array(col[::-1],np.float32),np.array(col[::-1],np.float32)
def put(im,s,y,size,track=4,wt=900,col=WHITE,glow=.5,op=1.):
    a,sh,gl,c=text(s,size,track,wt,col,glow);y0=int(y-a.shape[0]//2);r=im[y0:y0+a.shape[0]]
    r[:]=r*(1-.85*sh*op)+gl*op;r[:]=r*(1-a*op)+c*a*op
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
VIG=np.clip(1.12-.85*(((xx/W-.5)/.72)**2+((yy/H-.5)/.75)**2),.12,1)[...,None]
BAND=(np.clip(1-(np.abs(yy-H/2)/72)**3,0,1)*.9)[...,None]
rng=np.random.default_rng(7)
GR=[cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),.8)[...,None]*.030 for _ in range(6)]
P=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(-35,35),rng.uniform(-70,-15),rng.uniform(1.2,4),rng.uniform(.25,.8)) for _ in range(38)]
BP=[(rng.uniform(0,W),rng.normal(0,20),rng.uniform(-60,60),rng.uniform(2,6)) for _ in range(46)]
HT=(.90+.10*np.sin(xx*.75)*np.sin(yy*.75))[...,None]
@functools.lru_cache(8)
def shade(y):return 1-.58*np.exp(-((yy-y)/105)**2)[...,None]
def split(a,l,t):
    im=np.concatenate([pic(a,H//2,t),pic(l,H//2,t)],0)*VIG
    im=im*(1-BAND)
    for x,dy,v,s in BP:
        px=int((x+v*t)%W);py=int(H/2+dy*1.6);q=int(s);im[py:py+q,px:px+q]=.85
    return im
def warp(im,dx,dy,rot,z):
    m=cv2.getRotationMatrix2D((W/2,H/2),rot,z);m[0,2]+=dx;m[1,2]+=dy
    return cv2.warpAffine(im,m,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
DEC=[1,-.78,.55,-.36,.2,-.1,.04,0,0]
def shake(t,n,f):
    """t desde o corte; troca de lado a cada 1/30s, alternando horizontal e diagonal"""
    side=1 if n%2==0 else -1;u=t*30
    if u>=7 or u<0:return 0,0,0
    i=int(u);k=u-i;k=k*k*(3-2*k)
    def pt(i):
        a=DEC[i]*105*f*side;return np.array([a*(1. if (i+n//2)%2==0 else .45),a*(.10 if (i+n//2)%2==0 else 1.),-DEC[i]*1.6*f*side])
    return tuple(pt(i)*(1-k)+pt(i+1)*k)
def moved(im,fn,t,blur):
    if not blur:return warp(im,*fn(t))
    acc=0;N=16
    for j in range(N):acc=acc+warp(im,*fn(t+(j/N-.5)*1.5/FPS))
    return cv2.GaussianBlur(acc/N,(0,0),1.6)
def score(r):
    a=sum(x[1]=='A' for x in R[:r+1]);return f"{a} - {r+1-a}"
def frame(i):
    t=i/FPS;TF=DROP+32*BT
    if t<DROP:
        im=split('a_intro','l_intro',t)*(1-.75*np.exp(-((yy-H/2-130)/75)**2)[...,None])
        k=min(1,t/1.6);k=1-(1-k)**3
        put(im,"VERSUS",H/2,46,int(8+30*(1-k)),700,WHITE,.6)
        put(im,"KIYOTAKA AYANOKOJI",H/2-118,60,int(3+16*(1-k)),900,RED,.8,min(1,max(0,(t-.3)/.5)))
        put(im,"L LAWLIET",H/2+112,60,int(3+16*(1-k)),900,ICE,.7,min(1,max(0,(t-.55)/.5)))
        put(im,"DEATH NOTE  |  CANON",H/2+168,25,5,700,WHITE,.2,min(1,max(0,(t-.8)/.5)))
        z=lambda s:(0,0,0,1.02+.05*s/DROP+.5*max(0,(s-DROP+.22)/.22)**3)
        im=moved(im,z,t,t>DROP-.22);im=im*min(1,t/.5)**1.5;e=0;glow=.35
    elif t<TF:
        n=min(31,int((t-DROP)/BT));u=t-DROP-n*BT;r=n//2;c,w,f=R[r];half='1' if r<8 else '2'
        if n%2==0:
            im=split('a_cat'+half,'l_cat'+half,u).copy();k=1-(1-min(1,u/.6))**3
            put(im,c,H/2,54,int(2+13*(1-k)),900,WHITE,.7);f=.62;e=.75
        else:
            nm=f"{'a' if w=='A' else 'l'}_win{half}"+(('a' if r%2==0 else 'b') if w=='A' else '')
            Y=H*(.80 if nm=='l_win1' else .69);im=pic(nm,H,u)*VIG*shade(Y+30);col=RED if w=='A' else ICE
            fl=1. if u>.13 else (.35 if int(u*30)%2 else 1.)
            put(im,"KIYOTAKA AYANOKOJI" if w=='A' else "L LAWLIET",Y,60 if w=='A' else 72,3,900,col,.9,fl)
            put(im,score(r),Y+66,44,6,700,WHITE,.4);e=1.25 if w=='A' else 1.05
        left=BT-u;hi=float((im[::8,::8].mean(-1)>.55).mean());e*=max(.22,1-2.1*hi)
        def fn(s,n=n,f=f,b=BT):
            dx,dy,ro=shake(s,n,f);p=max(0,s)/b;q=1-(1-min(1,p))**2
            z=1.03+(.05*q if n%4<2 else .05*(1-q))+.10*f*np.exp(-max(0,s)/.07)
            o=max(0,(s-b+.05)/.05)**2;return dx,dy+(70*o if n%2 else 45*o),ro,z
        im=moved(im,fn,u,u<.26 or left<.06)
        g=np.exp(-u/.15);im=im*(1+e*g)+.10*e*g*(np.array(ICE[::-1],np.float32) if (n%2 and w=='L') else 1)
        im=im*(1-.22*max(0,1-left/.25));glow=.30+.35*g
    else:
        u=t-TF;im=pic('a_final',H,u)*VIG*shade(H*.70)
        k=1-(1-min(1,u/.8))**3
        put(im,"KIYOTAKA AYANOKOJI",H*.655,57,int(3+10*(1-k)),900,RED,.9)
        put(im,"MID DIFF (+)",H*.655+72,54,int(6+14*(1-k)),900,WHITE,.7)
        put(im,"14 - 2",H*.655+130,38,6,700,WHITE,.3)
        fn=lambda s:(*shake(s,1,1.3),1.12-.09*(1-(1-min(1,max(0,s)/1.6))**2)+.07*np.exp(-max(0,s)/.08))
        im=moved(im,fn,u,u<.26);g=np.exp(-u/.17);im=im*(1+1.8*g)+.35*g;glow=.35+.3*g
        im=im*np.clip((31.42-t)/.45,0,1)
    s=cv2.resize(np.clip(im-.62,0,1),(W//8,H//8),interpolation=cv2.INTER_AREA)
    im=im+cv2.resize(cv2.GaussianBlur(s,(0,0),5),(W,H))*glow*1.6
    for tc,a in((DROP,.20),(DROP+16*BT,.12)):          # flash vermelho no drop e na metade
        d=t-tc;o=max(0,1+d/a)**2 if d<0 else max(0,1-d/.24)
        if 0<o:
            o=min(1,o);im=im*(1-o)+np.array([.22,.13,.80],np.float32)*HT*o
    fade=1 if t<31 else np.clip((31.42-t)/.45,0,1)
    for x,y,vx,vy,rr,o in P:
        px=(x+vx*t+14*np.sin(t+x))%W;py=(y+vy*t)%H
        X,Y_=int(px),int(py);q=im[max(0,Y_-6):Y_+7,max(0,X-6):X+7];gy,gx=np.mgrid[max(0,Y_-6):max(0,Y_-6)+q.shape[0],max(0,X-6):max(0,X-6)+q.shape[1]];q+=(np.clip(rr+.5-np.hypot(gx-px,gy-py),0,1)*o*fade)[...,None]
    if (i//4)%23 in(3,4):
        xs=int((i//4*373)%W);im[:,xs:xs+2]+=.16*fade
    im=im+GR[(i//2)%6]*(.4+.6*fade)
    return (np.clip(im,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='still':
        for t in sys.argv[2:]:cv2.imwrite(D+f's_{float(t):06.2f}.jpg',frame(round(float(t)*FPS)))
    else:
        a,b=int(sys.argv[1]),int(sys.argv[2])
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','12','-threads','1',D+f'part_{a:05d}.mkv'],stdin=subprocess.PIPE)
        for i in range(a,b):p.stdin.write(frame(i).tobytes())
        p.stdin.close();sys.exit(p.wait())
