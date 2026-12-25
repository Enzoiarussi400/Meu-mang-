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
@functools.lru_cache(70)
def src(name,k):
    im=cv2.imread(D+f'u/{name}_{k:03d}.jpg');assert im is not None,(name,k)
    return grade(im,M[name][7],M[name][8])
def pic(name,t):
    sp=M[name][2]
    if sp==0:return src(name,0)
    k=max(0,t)*sp*30;i=int(k);f=k-i
    if sp>=.95:return src(name,i)
    return src(name,i)*(1-f)+src(name,i+1)*f
VIG=np.clip(1.10-.95*(((xx/W-.5)/.70)**2+((yy/H-.5)/.72)**2),.06,1)[...,None]
def split(a,l,t):
    ia=pic(a,t);sway=3*np.sin(t*5)
    if M[a][2]==0:ia=cv2.warpAffine(ia,np.array([[1.04,0,-21+16*t],[0,1.04,-14+sway]],F4),(W,H//2),borderMode=cv2.BORDER_REFLECT)
    return np.concatenate([ia,pic(l,t)],0)*VIG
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
def neon(im,s,y,f,size,track,col,k=1.,flick=None,sweep=None,shadow=.55):
    b,g1,g2,g3,sh,tw,pos=glowset(s,f,size,track);y0=int(y-b.shape[0]//2);a,e=max(0,y0),min(H,y0+b.shape[0]);S=slice(a-y0,e-y0)
    op=np.ones((1,W,1),F4)
    if flick is not None:
        for i,(p,q) in enumerate(pos):
            v=smooth((flick-.022*((i*7)%5))/.05)*(1. if flick>.14 or (int(flick*30)+i*3)%4 else .25);op[:,max(0,int(p-track/2)):int(q+track/2)+1]=v
    r=im[a:e];r*=1-shadow*np.clip(sh[S][...,None]*1.5,0,1)*op
    c=col
    if sweep is not None:                               # brilho branco atravessando o nome na cor do personagem
        w=np.exp(-((xx[0]-W/2-sweep*tw*.75)/(tw*.24+40))**2)[None,:,None];c=(col*.30+.70)*(1-w)+WH*w
    else:c=np.broadcast_to(WH,(1,W,3))
    r+=(g1[S][...,None]*(col*.7+.3)*.55+g2[S][...,None]*col*1.15+g3[S][...,None]*col*1.5)*k*op
    al=b[S][...,None]*op;r[:]=r*(1-al)+c*al*min(1.25,.75+.35*k)
ATT=(1-.86*np.exp(-((np.arange(640)-365)/142)**6)).astype(F4)[:,None,None]
def dyn(im,y0,h,draw,col,core=1.,g=1.,s=2,att=None):
    """desenha tracos (mascara) numa faixa e soma nucleo claro + glow"""
    m=np.zeros((h//s,W//s),np.uint8);draw(m,1/s);m=m.astype(F4)/255
    g1=cv2.GaussianBlur(m,(0,0),2.2);g2=blur(m,8);g3=blur(m,24)
    l=m[...,None]*(col*.35+.65)*core+(g1[...,None]*.7+g2[...,None]*1.0+g3[...,None]*1.3)*col*g
    l=cv2.resize(l,(W,h));add(im,y0,l if att is None else l*att)
rng=np.random.default_rng(11)
SH=[(rng.uniform(-1,1),rng.normal(0,1),rng.uniform(.3,1),rng.uniform(5,15),rng.uniform(0,6.28),rng.uniform(-5,5)) for _ in range(64)]
def quad(m,x,y,r,a,v,e=.45):
    p=[(x+r*np.cos(a+q)*(1 if j%2 else e),y+r*np.sin(a+q)*(1 if j%2 else e)) for j,q in enumerate((0,1.4,3.1,4.6))]
    cv2.fillConvexPoly(m,np.int32(np.array(p)*8),int(v),cv2.LINE_AA,3)
def laser(im,y,u,col,k=1.,rx=300,ring=True,col2=None):
    """linha de luz + anel tracejado girando + setas + estilhacos"""
    fl=1+.10*np.sin(u*71)+.07*np.sin(u*113)
    d=np.abs(yy[:,:1]-y);prof=(np.exp(-(d/2.2)**2)*1.5)[...,None]
    ext=out(u/.16);ed=np.clip((ext*W*.56-np.abs(xx[0]-W/2))/40,0,1)[None,:,None]
    cl=col if col2 is None else col*np.clip(.5-(xx[0]-W/2)/W*2.2,0,1)[None,:,None]+col2*np.clip(.5+(xx[0]-W/2)/W*2.2,0,1)[None,:,None]
    hole=1-(.75*np.exp(-((xx[0]-W/2)/(rx*.86))**8))[None,:,None] if ring else 1.
    wob=(.8+.2*np.sin(xx[0]*.013+u*9)*np.sin(xx[0]*.031-u*14))[None,:,None]
    y0=max(0,int(y-330));y1=min(H,int(y+330));q=slice(y0,y1);dd=d[q][...,None]
    im[q]+=ed*fl*k*(prof[q]*(cl*.3+.7)*hole+np.exp(-(dd/9)**2)*cl*.75*hole+np.exp(-(dd/34)**2)*cl*.42*wob+np.exp(-(dd/125)**2)*cl*.24*wob)
    h=300;yo=int(y-h//2)
    def dr(m,s):
        cy=h/2
        if ring:
            z=out((u-.03)/.22,4);z=z*(1+.10*np.sin(min(1,u/.3)*np.pi));N=30
            for j in range(N):
                if u<.03:break
                a=2*np.pi*(j+u*3.2)/N;b=a+2*np.pi/N*.55
                P=[((W/2+rx*z*np.cos(t))*s*8,(cy+58*z*np.sin(t))*s*8) for t in np.linspace(a,b,4)]
                cv2.polylines(m,[np.int32(P)],False,235,2,cv2.LINE_AA,3)
        v=out(u/.42,2);far=W/2-40;near=rx+36
        for sg in(-1,1):                                # setas correm para o texto e viram estrela
            x=W/2+sg*(far+(near-far)*v);r=20*(1-.25*v)
            cv2.fillConvexPoly(m,np.int32(np.array([(x-sg*r*1.1,cy),(x+sg*r,cy-r*.62),(x+sg*r*.55,cy),(x+sg*r,cy+r*.62)])*s*8),255,cv2.LINE_AA,3)
        for i,(a,b,c,r,p,w) in enumerate(SH[:46]):
            sg=1 if a>0 else -1;x=W/2+sg*(rx*.55+(abs(a)*330+60)*out(u/.5,2)*c+30*u);yq=cy+b*(10+34*out(u/.4)*(1-abs(a)*.4))
            quad(m,x*s,yq*s,r*.8*s,p+w*u,170*c*(1-.5*u))
    dyn(im,yo,h,dr,cl if col2 is None else col*.5+col2*.5,.95,.8*k)
# ---------- simbolos: rei do xadrez e L gotico ----------
def contour(ch,font,size):
    F=ImageFont.truetype(font,size);b=F.getbbox(ch);im=Image.new('L',(b[2]-b[0]+20,b[3]-b[1]+20));ImageDraw.Draw(im).text((10-b[0],10-b[1]),ch,font=F,fill=255)
    a=np.asarray(im);cs,_=cv2.findContours((a>127).astype('u1'),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    o=[]
    for c in cs:
        if len(c)<60:continue
        c=c[:,0].astype(F4);k=np.ones(9)/9
        c=np.stack([np.convolve(np.r_[c[-4:,i],c[:,i],c[:4,i]],k,'valid') for i in(0,1)],1);o.append(c-[a.shape[1]/2,a.shape[0]/2])
    return o
EMB={'A':contour('\u265A','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',560),'L':contour('L',B+'fonts/unifrakturmaguntia.ttf',600)}
ATF=ATT.copy();ATF[365:]=np.minimum(ATF[365:],ATT[365])      # final: base some atras do placar
def emblem(im,w,y,u,col,k=1.,sc=1.,att=None):
    if w=='L':sc*=.84
    h=640;p=out((u-.05)/.42,2)
    if p<=0:return
    def dr(m,s):
        for c in EMB[w]:
            n=max(2,int(len(c)*p));z=sc*s
            cv2.polylines(m,[np.int32((c[:n]*z+[W/2*s,h/2*s])*8)],p>=1,215,2,cv2.LINE_AA,3)
            if p<1:cv2.circle(m,tuple(int(v) for v in (c[n-1]*z+[W/2*s,h/2*s])),4,255,-1)
    dyn(im,int(y-h/2),h,dr,col,.75*k,.85*k,att=ATT if att is None else att)
AMB=lambda y:np.exp(-((xx-W/2)/470)**2-((yy-y)/290)**2)[...,None]
AMBC={}
def name(im,w,y,u,col,score=None,k=1.,extra=None):
    if y not in AMBC:AMBC[y]=AMB(y)
    A=AMBC[y];pul=1+.12*np.sin(u*23);im*=1-.62*A;im+=A*col*.20*k*pul
    emblem(im,w,y-25,u,col,.85*k,1.1,ATF if extra else None)
    def dr(m,s):
        for i,(a,b,c,r,p,v) in enumerate(SH):
            sg=1 if a>0 else -1;e=out(u/.38,3);x=W/2+sg*(150+(abs(a)*300+60)*e*c+45*u*c);yq=200+b*(26+58*e)-18*u*c
            quad(m,x*s,yq*s,r*(1.25-.3*u)*s,p+v*u,205*c)
    dyn(im,int(y-200),400,dr,col,.8,.75*k)
    a,b=("KIYOTAKA","AYANOKOJI") if w=='A' else ("L","LAWLIET")
    sw=-1.1+2.2*out(u/.75,2)
    neon(im,a,y-56,'eb',62,12,col,.95*k,u+.05,sw)
    neon(im,b,y+22,'eb',118,6 if w=='A' else 12,col,1.05*k,u,sw,.55 if w=='A' else .9)
    if extra:neon(im,extra,y+122,'ls',50,int(9+16*(1-out(u/.7))),col,1.1*k)
    if score:neon(im,score,y+(188 if extra else 112),'ls',36 if extra else 40,9,col,.6)
# ---------- movimento ----------
DEC=[1,-.78,.55,-.36,.2,-.1,.04,0,0]
def shake(t,n,f):
    side=1 if n%2==0 else -1;u=t*30
    if u>=7 or u<0:return 0,0,0
    i=int(u);k=u-i;k=k*k*(3-2*k)
    def pt(i):
        a=DEC[i]*110*f*side;return np.array([a*(1. if (i+n//2)%2==0 else .45),a*(.10 if (i+n//2)%2==0 else 1.),-DEC[i]*1.8*f*side])
    return tuple(pt(i)*(1-k)+pt(i+1)*k)
TILT={3:13,7:-16,10:16,13:-11,15:15}                    # rounds com giro forte no resultado
def warp(im,dx,dy,rot,z):
    m=cv2.getRotationMatrix2D((W/2,H/2),rot,z);m[0,2]+=dx;m[1,2]+=dy
    return cv2.warpAffine(im,m,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def moved(im,fn,t,b):
    if not b:return warp(im,*fn(t))
    acc=np.zeros_like(im);N=22
    for j in range(N):acc+=warp(im,*fn(t+(j/N-.5)*1.5/FPS))
    return cv2.GaussianBlur(acc/N,(0,0),1.9)
def bulge(im,k):
    x=(xx/W-.5)*2;y=(yy/H-.5)*2;r=x*x+y*y;s=1-k*np.exp(-r*1.1)
    return cv2.remap(im.astype(F4),((x*s/2+.5)*W).astype(F4),((y*s/2+.5)*H).astype(F4),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def rgb(im,d):
    d=int(round(d))
    if d:
        im=im.copy();im[:,d:,2]=im[:,:-d,2].copy();im[:,:-d,0]=im[:,d:,0].copy()
    return im
def bars(im,i,n):
    g=np.random.default_rng(n*97+i//2);im=im.copy()
    for _ in range(4):
        y=int(g.integers(0,H-120));h=int(g.integers(14,110));im[y:y+h]=np.roll(im[y:y+h],int(g.integers(-90,90)),1)
    y=int(g.integers(60,H-60));im[y:y+3]+=.55
    return im
GR=[cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(F4),(0,0),.8)[...,None]*.024 for _ in range(6)]
P=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(-35,35),rng.uniform(-90,-20),rng.uniform(1.2,4.2),rng.uniform(.25,.85)) for _ in range(44)]
def frame(i):
    t=i/FPS;fade=1 if t<31 else float(np.clip((31.42-t)/.45,0,1));pc=WH
    if t<DROP:
        im=split('a_intro','l_intro',t);k=out(t/1.6)
        im*=1-.72*np.exp(-((yy-H/2)/215)**2)[...,None]
        laser(im,H/2,max(0,t-.25),RED,.8*smooth((t-.25)/.3),330,False,ICE)
        neon(im,"VERSUS",H/2,'eb',150,int(16+34*(1-k)),RED*.62+ICE*.38,.75,t-.35,-1.1+.55*(t%4),.4)
        neon(im,"KIYOTAKA AYANOKOJI",H/2-112,'eb',66,int(5+14*(1-k)),RED,.95,t-.55,None)
        neon(im,"[ CLASSROOM OF THE ELITE | LN ]",H/2-172,'eb',32,4,RED,.6,t-.8,None)
        neon(im,"L LAWLIET",H/2+112,'eb',66,int(5+14*(1-k)),ICE,.95,t-.7,None)
        neon(im,"[ DEATH NOTE | CANON ]",H/2+172,'eb',32,4,ICE,.6,t-.95,None)
        fn=lambda s:(0,0,3.0*max(0,(s-DROP+.3)/.3)**2,1.02+.05*s/DROP+.6*max(0,(s-DROP+.25)/.25)**3)
        im=moved(im,fn,t,t>DROP-.3);im*=smooth(t/.6);glow=.4
        if t>DROP-.25:im=rgb(im,18*((t-DROP+.25)/.25)**2)
    elif t<TF:
        n=min(31,int((t-DROP)/BT));u=t-DROP-n*BT;r=n//2;c,w,f=R[r];h='1' if r<8 else '2';col=RED if w=='A' else ICE;win=n%2
        esc=.72+.55*(n/31)**1.6;left=BT-u;pc=col*.5+.5
        if not win:
            im=split('a_cat'+h,'l_cat'+h,u);im*=1-.55*np.exp(-((yy-H/2)/105)**2)[...,None]
            size=62 if len(c)<14 else 54;tr=int(12+12*(1-out(u/.5)));tw=mask(c,'ls',size,12)[1]
            laser(im,H/2,u,col,.95,tw/2+62);neon(im,c,H/2,'ls',size,tr,col,1.,u);f=.62;e=.8
        else:
            im=pic(f"{'a' if w=='A' else 'l'}_win{h}",u)*VIG
            a=sum(x[1]=='A' for x in R[:r+1]);name(im,w,H*(.80 if (w,h)==('L','1') else .765),u,col,f"{a} - {r+1-a}",.9+.2*esc);e=1.35 if w=='L' or h=='1' else .85
        tilt=TILT.get(r,0) if win else 0
        def fn(s,n=n,f=f):
            dx,dy,ro=shake(s,n,f);q=out(s/BT,2);v=max(0,s)
            ro+=tilt*np.exp(-v/.13)*np.cos(v*17)
            z=1.03+(.05*(1-q) if win else .05*q)+.14*f*np.exp(-v/.07)+abs(tilt)*.007*np.exp(-v/.13)
            o=max(0,(s-BT+.06)/.06)**2;return dx,dy+(80 if n%4<2 else -80)*o,ro,z
        hi=float((im[::8,::8].mean(-1)>.55).mean());damp=max(.35,1-1.7*hi)
        im=moved(im,fn,u,u<(.42 if tilt else .26) or left<.07)
        if win and u<.22:im=bulge(im,.38*f*np.exp(-u/.07))
        if u<.25:im=rgb(im,20*f*np.exp(-u/.07))
        if (win and r in(1,3,5,7,10,12,14,15) or n in(16,28,30)) and .03<u<.13:im=bars(im,i,n)
        g=np.exp(-u/.13)*esc*damp;im=im*(1+e*g)+(.16 if win else .08)*g*(col*.4+.6)
        if r>=12:im+=.40*np.exp(-u/.055)*damp*(1 if win else .5)     # reta final: batida mais branca
        d=smooth((.105-left)/.105);im*=1-(.88 if n!=15 else .3)*d;im*=1-.12*max(0,1-left/.3)
        if u<.034:im*=.55+.45*u/.034
        glow=.34+.30*g
    else:
        u=t-TF;im=pic('a_final',u)*VIG;pc=RED*.5+.5
        name(im,'A',H*.67,u,RED,"14 - 2",1.15,"MID DIFF (+)")
        def fn(s):
            v=max(0,s);dx,dy,ro=shake(s,1,1.3);ro+=-14*np.exp(-v/.14)*np.cos(v*16)
            return dx,dy,ro,1.10-.07*out(v/1.6,2)+.2*np.exp(-v/.09)
        im=moved(im,fn,u,u<.45);g=np.exp(-u/.17)
        if u<.25:im=rgb(bulge(im,.45*np.exp(-u/.08)),24*np.exp(-u/.08))
        im=im*(1+1.7*g)+.45*g;glow=.36+.3*g;im*=fade
    s=cv2.resize(np.clip(im-.60,0,1.2),(W//8,H//8),interpolation=cv2.INTER_AREA)
    im=im+cv2.resize(cv2.GaussianBlur(s,(0,0),5),(W,H))*glow*1.35+cv2.resize(cv2.GaussianBlur(s,(0,0),14),(W,H))*glow*.6
    for tc,a in((DROP,.20),(DROP+16*BT,.12)):
        d=t-tc;o=max(0,1+d/a)**2 if d<0 else max(0,1-d/.22)
        if o>0:o=min(1,o);im=im*(1-o)+C(.86,.06,.16)*o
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
