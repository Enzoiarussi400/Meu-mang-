import ncnn,cv2,numpy as np,sys,os,json
from multiprocessing import Pool
from clips import *
import interp
P=B+'up/x/realesrgan_ncnn_py/models/realesr-animevideov3-x4.'
def frames(name):
    f,a,b,x0,y0,w,h,*_=M[name];st=f.endswith('jpg');v=None if st else cv2.VideoCapture(D+f);fps=30 if st else v.get(5)
    if st:i0=i1=0;rev=False
    elif isinstance(a,tuple):i0,i1=a;rev=False
    else:rev=b<a;i0,i1=[int(round(q*fps)) for q in sorted((a,b))]
    F=[]
    for i in range(i1+1):                                   # leitura sequencial: indice exato
        ok,x=(True,cv2.imread(D+f)) if st else v.read();assert ok,(name,i)
        if i<i0:continue
        if x0<0:
            ih,iw=x.shape[:2];pd=int(round(-x0*iw));q=cv2.copyMakeBorder(x,0,0,pd,pd,cv2.BORDER_REFLECT_101);b=cv2.GaussianBlur(q,(0,0),14)
            r=np.abs(np.arange(iw+2*pd)-(iw+2*pd)/2)-(iw/2-10);m=np.clip(r/22,0,1)[None,:,None];dk=1-.35*np.clip(r/pd,0,1)[None,:,None]
            x=((q*(1-m)+b*m)*dk).astype('u1');cw=x.shape[1];yq=int(y0*ih);F.append(x[yq:yq+int(cw*h/W)]);continue
        ih,iw=x.shape[:2];cw=w*iw;ch=cw*h/W;yy=y0*ih
        if yy+ch>ih:ch=ih-yy;c2=ch*W/h;xx=x0*iw+(cw-c2)/2;cw=c2
        else:xx=x0*iw
        F.append(x[int(yy):int(yy+ch),int(xx):int(xx+cw)])
    if rev:F=F[::-1]
    s=lambda x:cv2.resize(x,(200,200),interpolation=3).astype(int);keep=[0]
    for i in range(1,len(F)):
        if abs(s(F[i])-s(F[keep[-1]])).mean()>.35:keep.append(i)   # descarta desenho repetido
    return F,keep
def block(a,b):return float(cv2.resize(abs(a.astype('f4')-b).mean(-1),(8,8),interpolation=3).max())
def up_init():
    global n;n=ncnn.Net();n.opt.num_threads=1;n.opt.use_fp16_packed=n.opt.use_fp16_storage=n.opt.use_fp16_arithmetic=False;n.opt.use_winograd_convolution=False
    n.load_param(P+'param');n.load_model(P+'bin')
def up(a):
    name,k,im=a;h=M[name][6]
    if im.shape[1]>640:im=cv2.resize(im,(640,round(640*im.shape[0]/im.shape[1])),interpolation=cv2.INTER_AREA)
    K=np.ascontiguousarray(cv2.cvtColor(im,4).astype('f4').transpose(2,0,1)/255);q=ncnn.Mat(K);m=q.clone();ex=n.create_extractor();ex.input(n.input_names()[0],m)
    r,o=ex.extract(n.output_names()[0]);o=np.array(o).copy();o=cv2.cvtColor((np.clip(o.transpose(1,2,0),0,1)*255+.5).astype('u1'),4)
    o=cv2.resize(o,(W,h),interpolation=cv2.INTER_AREA if o.shape[1]>W else cv2.INTER_CUBIC);e=block(cv2.resize(o,im.shape[1::-1],interpolation=3),im)
    cv2.imwrite(D+f'q/{name}_{k:03d}.png',o,[cv2.IMWRITE_PNG_COMPRESSION,1]);return name,k,e
def in_init():global N;N=interp.load()
def ip(a):
    name,j,i0,i1,t=a;A=cv2.imread(D+f'q/{name}_{i0:03d}.png')
    if t<.05:o=A;e=0
    else:
        C=cv2.imread(D+f'q/{name}_{i1:03d}.png');o=interp.mid(N,A,C,t) if t<=.95 else C;e=block(o,A*(1-t)+C*t)
    cv2.imwrite(D+f'i/{name}_{j:03d}.jpg',o,[1,96]);return name,j,e
if __name__=='__main__':
    only=sys.argv[1:] or list(M);U=[];I=[]
    for nm in only:
        F,k=frames(nm);m=M[nm];J=nout(m);U+=[(nm,i,F[i]) for i in k if not os.path.exists(D+f'q/{nm}_{i:03d}.png')];k=np.array(k)
        if len(F)==1:continue
        for j in range(J):
            s=ramp(j/60/m[9],m[10])*(len(F)-1);s=min(s,k[-1]);q=min(np.searchsorted(k,s,'right')-1,len(k)-2);I.append((nm,j,int(k[q]),int(k[q+1]),float((s-k[q])/(k[q+1]-k[q]))))
        print(nm,'lidos',len(F),'desenhos unicos',len(k),'-> saida',J,flush=True)
    I=[a for a in I if not os.path.exists(D+f'i/{a[0]}_{a[1]:03d}.jpg')]
    with Pool(4,up_init,maxtasksperchild=5) as p:
        for r in p.imap_unordered(up,U,chunksize=1):
            if r[2]>22:print('UPSCALE?',r,flush=True)
    print('upscale ok',len(U),flush=True)
    with Pool(4,in_init,maxtasksperchild=12) as p:
        for r in p.imap_unordered(ip,I):
            if r[2]>45:print('INTERP?',r,flush=True)
    print('interp ok',len(I),flush=True)
