import cv2,numpy as np,sys,subprocess,functools,os
from PIL import Image,ImageDraw,ImageFont
from clips import *
cv2.setNumThreads(1);F4=np.float32
FPS=60;DROP,BT,TOTAL=4.001,.80801,31.60;TF=DROP+32*BT
C=lambda r,g,b:np.array([b,g,r],F4)
RED=C(1.,.10,.24);ICE=C(.16,.60,1.);WH=C(1,1,1)
R=[("FULL-SCALE IQ","A",1.),("EMOTIONAL INTEL","A",.75),("SOCIAL INTEL","A",.85),("ADVERSITY CAPACITY","A",1.),("MANIPULATION","A",.95),("DECEPTION","A",.8),("THINKING","A",.7),("REASONING","L",1.2),
("PLANNING","A",1.),("STRATEGY","A",.85),("DEDUCTION","L",1.2),("PSYCHOLOGY","A",.9),("FORESIGHT","A",.85),("SENSORY","A",.9),("ADAPTABILITY","A",1.05),("OVERALL","A",1.25)]
yy,xx=np.mgrid[0:H,0:W].astype(F4)
def smooth(x):x=min(1,max(0,x));return x*x*(3-2*x)
def out(x,p=3):return 1-(1-min(1,max(0,x)))**p
def blur(a,s):
    """blur gaussiano barato: reduz antes quando o raio e grande"""
    if s<4:return cv2.GaussianBlur(a,(0,0),s)
    k=max(2,int(s/2.5));h,w=a.shape[:2]
    b=cv2.GaussianBlur(cv2.resize(a,(max(1,w//k),max(1,h//k)),interpolation=cv2.INTER_AREA),(0,0),s/k)
    return cv2.resize(b,(w,h))
# ---------- imagem / CC ----------
def grade(x,g,side):
    x=np.clip(x.astype(F4)/255*g,0,1.2)
    if side=='V':                                       # laranja -> vermelho sangue
        r,gg,b=x[...,2],x[...,1],x[...,0];l=.3*r+.6*gg+.1*b
        x=np.stack([b*.35+l*.12,gg*.10+b*.18,r*.95],-1);x=x*(.42+.75*np.clip(gg[...,None]*2.2,0,1))
    l=(x@np.array([.114,.587,.299],F4))[...,None]
    if side!='V':x=l+(x-l)*(1.15 if side=='A' else .50)
    x=np.clip(x,0,1);x=x*.25+(x*x*(3-2*x))*.75
    sh=(1-l)**2;hi=l*l
    if side=='L':x=x*np.array([1.08,1.0,.88],F4)+sh*np.array([.085,.035,0],F4)
    else:x=x*np.array([.94,.88,1.05],F4)+sh*np.array([.03,0,.055],F4)
    return np.clip(x*.94,0,1)
@functools.lru_cache(56)
def src(name,k):
    im=cv2.imread(D+f'i/{name}_{k:03d}.jpg');assert im is not None,(name,k)
    return grade(im,M[name][7],M[name][8])
def pic(name,t):return src(name,min(nout(M[name])-1,max(0,int(round(t*FPS)))))
VIG=np.clip(1.08-.80*(((xx/W-.5)/.70)**2+((yy/H-.5)/.72)**2),.06,1)[...,None]
def split(a,l,t):return np.concatenate([pic(a,t),pic(l,t)],0)*VIG
# ---------- texto neon ----------
def fnt(f,s):return ImageFont.truetype(B+f'fonts/{f}.ttf',s)
@functools.lru_cache(300)
def mask(s,f,size,track):
    F=fnt(f,size);ws=[F.getlength(c) for c in s];tw=sum(ws)+track*(len(s)-1);hh=int(size*1.7)
    m=Image.new('L',(W,hh));d=ImageDraw.Draw(m);x=(W-tw)/2;top=F.getbbox('H')
    y=hh/2-(top[1]+top[3])/2;pos=[]
    for c,w in zip(s,ws):d.text((x,y),c,font=F,fill=255);pos.append((x,x+w));x+=w+track
    return np.asarray(m,F4)/255,tw,pos
@functools.lru_cache(300)
def glowset(s,f,size,track):
    a,tw,pos=mask(s,f,size,track);p=130;b=np.pad(a,((p,p),(0,0)))
    return b,blur(b,3.2),blur(b,13),blur(b,42),blur(np.clip(b*1.3,0,1),7),tw,pos
def add(im,y0,layer):
    a,b=max(0,y0),min(H,y0+layer.shape[0]);im[a:b]+=layer[a-y0:b-y0]
def neon(im,s,y,f,size,track,col,k=1.,u=9.,sweep=None,shadow=.45):
    p=out(u/.34,4);al0=smooth(u/.13)
    if al0<=0:return
    b,g1,g2,g3,sh,tw,pos=glowset(s,f,size,track);h=b.shape[0];z=1+.10*(1-p)
    m=np.array([[z,0,W/2*(1-z)],[0,z,h/2*(1-z)+(y-int(y))]],F4)
    w=lambda q:cv2.warpAffine(q,m,(W,h),flags=cv2.INTER_LINEAR) if z>1.0004 else q
    b,g1,g2,g3,sh=[w(q)[...,None]*al0 for q in(b,g1,g2,g3,sh)]
    y0=int(y)-h//2;a,e=max(0,y0),min(H,y0+h);S=slice(a-y0,e-y0)
    r=im[a:e];r*=1-shadow*np.clip(sh[S]*1.4,0,1);c=np.broadcast_to(WH*.97+col*.03,(1,W,3))
    if sweep is not None:
        q=np.exp(-((xx[0]-W/2-sweep*tw*.75)/(tw*.30+40))**2)[None,:,None];c=(col*.22+.74)*(1-q)+WH*q
    r+=(g1[S]*(col*.7+.3)*.38+g2[S]*col*.62+g3[S]*col*.62)*k;r[:]=r*(1-b[S])+c*b[S]
def dyn(im,y0,h,draw,col,core=1.,g=1.,s=2,att=None):
    """desenha tracos (mascara) numa faixa e soma nucleo claro + glow"""
    m=np.zeros((h//s,W//s),np.uint8);draw(m,1/s);m=m.astype(F4)/255
    g1=cv2.GaussianBlur(m,(0,0),2.2);g2=blur(m,8);g3=blur(m,24)
    l=m[...,None]*(col*.35+.65)*core+(g1[...,None]*.7+g2[...,None]*1.0+g3[...,None]*1.3)*col*g
    l=cv2.resize(l,(W,h));add(im,y0,l if att is None else l*att)
def line(im,y,u,col,k,gap,col2=None):
    """linha de luz fina, aberta em volta do texto, com um reflexo que passa devagar"""
    e=out(u/.45,3);d=(yy[:,:1]-y);x=np.abs(xx[0]-W/2);ext=gap+(W/2+30-gap)*e
    ed=np.clip((x-gap)/26,0,1)*np.clip((ext-x)/90,0,1)*(1-.45*np.clip((x-gap)/(W/2-gap),0,1));ed=ed[None,:,None]
    cl=col if col2 is None else col*np.clip(.5-(xx[0]-W/2)/W*2.2,0,1)[None,:,None]+col2*np.clip(.5+(xx[0]-W/2)/W*2.2,0,1)[None,:,None]
    gl=(np.exp(-((x-gap-(W/2-gap)*1.3*smooth(u/.75))/70)**2))[None,:,None]
    y0,y1=int(y-190),int(y+190);q=d[y0:y1][...,None]
    im[y0:y1]+=k*ed*(np.exp(-(q/1.7)**2)*(cl*.35+.65)*(.85+.8*gl)+np.exp(-(q/8)**2)*cl*(.42+.5*gl)+np.exp(-(q/38)**2)*cl*.20)
    im[y0:y1]+=k*np.exp(-(q/85)**2)*cl*.10*e
_a={}
def name(im,w,y,u,col,score=None,k=1.,extra=None):
    if y not in _a:_a[y]=np.exp(-((xx-W/2)/520)**2-((yy-y-10)/230)**2)[...,None]
    A=_a[y]*smooth(u/.12);im*=1-.50*A;im+=A*col*.07*k
    a,b=("KIYOTAKA","AYANOKOJI") if w=='A' else ("L","LAWLIET");sw=-1.2+2.4*smooth(u/1.05)
    neon(im,a,y-62,'eb',50,16,col,.7*k,u-.05,None);neon(im,b,y+8,'eb',112,8 if w=='A' else 14,col,.9*k,u,sw,.5 if w=='A' else .75)
    if extra:neon(im,extra,y+104,'ls',46,12,col,.9*k,u-.16)
    if score:
        ys=y+(172 if extra else 96);line(im,ys,u-.06,col,.55*k,78);neon(im,score,ys,'ls',34,8,col,.45,u-.10)
# ---------- movimento: tudo funcao continua do tempo ----------
DIR=[(1,.12),(-1,.10),(.25,1),(-1,-.14),(1,-.10),(-.22,-1),(1,.16),(-1,.12)]
def drift(t):return 4.5*np.sin(t*1.7)+2.5*np.sin(t*2.9+1),4*np.sin(t*1.3+2)+2*np.sin(t*3.3),.22*np.sin(t*1.1+.5)
def cam(s,n,f,t0,last=False):
    """entra vindo de um lado, balanca como mola e sai acelerando para a proxima batida"""
    gx,gy,gr=drift(t0+s);v=max(0,s)
    dx,dy=DIR[n%8];A=88*f;m=np.exp(-v/.135);w=2*np.pi*4.3
    sp=-A*m*np.cos(w*v);x=dx*sp+gx;y=dy*sp+gy
    px=15*f*np.exp(-v/.19)*np.sin(2*np.pi*7.1*v);x+=-dy*px;y+=dx*px           # tremor menor cruzado
    ro=gr+1.5*f*m*np.sin(w*v+.6)*(1 if n%2 else -1);z=1.022+.10*f*np.exp(-v/.12)+.022*(v/BT if n%2==0 else 1-min(1,v/BT))
    if not last:
        q=max(0,min(1,(s-BT+.13)/.13))**3;ex,ey=DIR[(n+1)%8];x+=ex*80*q;y+=ey*80*q;z+=.05*q
    return x,y,ro,z
def warp(im,dx,dy,rot,z):
    m=cv2.getRotationMatrix2D((W/2,H/2),rot,z);m[0,2]+=dx;m[1,2]+=dy
    return cv2.warpAffine(im,m,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def moved(im,fn,t):
    a,b=fn(t-.45/FPS),fn(t+.45/FPS);d=max(abs(a[0]-b[0]),abs(a[1]-b[1]),abs(a[2]-b[2])*11,abs(a[3]-b[3])*620)
    N=int(min(26,max(1,d/2.2)))
    if N==1:return warp(im,*fn(t))
    acc=np.zeros_like(im)
    for j in range(N):acc+=warp(im,*fn(t+((j+.5)/N-.5)*.9/FPS))
    return acc/N
def rgb(im,d):
    d=int(round(d))
    if d:
        im=im.copy();im[:,d:,2]=im[:,:-d,2].copy();im[:,:-d,0]=im[:,d:,0].copy()
    return im
rng=np.random.default_rng(11)
GR=[cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(F4),(0,0),.8)[...,None]*.017 for _ in range(6)]
P=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(-35,35),rng.uniform(-90,-20),rng.uniform(1.2,4.2),rng.uniform(.15,.5)) for _ in range(22)]
BAND=np.exp(-((yy-H/2)/95)**2)[...,None];BI=np.exp(-((yy-H/2)/190)**2)[...,None]
ORN=np.exp(-((yy-H/2+34)/30)**2)[...,None]
def frame(i):
    t=i/FPS;fade=1 if t<31 else float(np.clip((31.42-t)/.45,0,1));fade=fade*fade*(3-2*fade);pc=WH
    if t<DROP:
        im=split('a_intro','l_intro',t);im*=1-.62*BI
        line(im,H/2,t-.3,RED,.75,372,ICE)
        neon(im,"VERSUS",H/2,'eb',132,20,RED*.55+ICE*.45,.62,(t-.4)*.5,-1.2+.6*t,.35)
        neon(im,"KIYOTAKA AYANOKOJI",H/2-108,'eb',62,6,RED,.75,(t-.65)*.5)
        neon(im,"[ CLASSROOM OF THE ELITE | LN ]",H/2-166,'eb',31,4,RED,.45,(t-.9)*.5)
        neon(im,"L LAWLIET",H/2+108,'eb',62,8,ICE,.75,(t-.8)*.5)
        neon(im,"[ DEATH NOTE | CANON ]",H/2+166,'eb',31,4,ICE,.45,(t-1.05)*.5)
        def fn(s):
            gx,gy,gr=drift(s);q=max(0,(s-DROP+.38)/.38)**3;return gx,gy,gr+2.*q,1.02+.045*s/DROP+.30*q
        im=moved(im,fn,t);im*=smooth(t/.8);glow=.26
    elif t<TF:
        n=min(31,int((t-DROP)/BT));T0=DROP+n*BT;u=t-T0;r=n//2;c,w,f=R[r];h='1' if r<8 else '2';col=RED if w=='A' else ICE;win=n%2
        esc=.62+.33*n/31;left=BT-u;pc=col*.4+.6;f=.75+.25*f
        if not win:
            im=split('a_cat'+h,'l_cat'+h,u);im*=1-.50*BAND;im*=1-.6*ORN
            size=54 if len(c)<14 else 48;tw=mask(c,'ls',size,11)[1]
            line(im,H/2,u,col,.85,tw/2+34);neon(im,c,H/2,'ls',size,11,col,.75,u);f*=.62;e=.42
        else:
            im=pic(f'a_win{h}' if w=='A' else 'l_win',u)*VIG
            a=sum(x[1]=='A' for x in R[:r+1]);name(im,w,H*.785,u,col,f"{a} - {r+1-a}",.85);e=.80
        hi=float((im[::8,::8].mean(-1)>.55).mean());damp=max(.35,1-1.7*hi)
        im=moved(im,lambda s:cam(s,n,f,T0),u)
        if u<.2:im=rgb(im,7*f*np.exp(-u/.06))
        g=np.exp(-u/.16)*esc*damp;im=im*(1+e*g)+(.09 if win else .04)*g*(col*.35+.65)
        im*=1-.42*smooth((.10-left)/.10);glow=.20+.12*g
    else:
        u=t-TF;im=pic('a_final',u)*VIG;pc=RED*.4+.6
        name(im,'A',H*.735,u,RED,"14 - 2",.95,"MID DIFF (+)")
        im=moved(im,lambda s:cam(s,1,1.15,TF,True),u);g=np.exp(-u/.20)
        if u<.2:im=rgb(im,8*np.exp(-u/.06))
        im=im*(1+.95*g)+.16*g;glow=.22+.14*g;im*=fade
    s=cv2.resize(np.clip(im-.60,0,1.2),(W//8,H//8),interpolation=cv2.INTER_AREA)
    im=im+cv2.resize(cv2.GaussianBlur(s,(0,0),5),(W,H))*glow*1.35+cv2.resize(cv2.GaussianBlur(s,(0,0),14),(W,H))*glow*.6
    for tc,a in((DROP,.16),(DROP+16*BT,.10)):
        d=t-tc;o=max(0,1+d/a)**2 if d<0 else max(0,1-d/.22)
        if o>0:o=min(1,o)*.72;im=im*(1-o)+C(.86,.06,.16)*o
    for x,y,vx,vy,rr,o in P:
        px=(x+vx*t+14*np.sin(t+x))%W;py=(y+vy*t)%H;X,Y=int(px),int(py);a,b=max(0,Y-6),max(0,X-6);q=im[a:Y+7,b:X+7]
        gy,gx=np.mgrid[a:a+q.shape[0],b:b+q.shape[1]];q+=(np.clip(rr+.5-np.hypot(gx-px,gy-py),0,1)*o*fade)[...,None].astype(F4)*pc
    im=im+GR[(i//2)%6]*(.4+.6*fade)
    im=np.where(im>.8,.8+.2*(1-np.exp(-(im-.8)/.2)),im)  # ombro suave: estoura sem ficar chapado
    return (np.clip(im,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='still':
        for t in sys.argv[2:]:cv2.imwrite(D+f's_{float(t):06.2f}.jpg',frame(round(float(t)*FPS)))
    else:
        a,b=int(sys.argv[1]),int(sys.argv[2])
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','12','-threads','1',D+f'part_{a:05d}.mkv'],stdin=subprocess.PIPE)
        for i in range(a,b):p.stdin.write(frame(i).tobytes())
        p.stdin.close();sys.exit(p.wait())
