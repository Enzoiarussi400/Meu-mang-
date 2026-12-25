import ncnn,cv2,numpy as np,sys
from multiprocessing import Pool
from clips import *
P=B+'up/x/realesrgan_ncnn_py/models/realesr-animevideov3-x4.'
def init():
    global n;n=ncnn.Net();n.opt.num_threads=1;n.opt.use_fp16_packed=n.opt.use_fp16_storage=n.opt.use_fp16_arithmetic=False;n.opt.use_winograd_convolution=False
    n.load_param(P+'param');n.load_model(P+'bin')
def job(a):
    name,k=a;f,t0,sp,x0,y0,w,h,*_=M[name]
    if f.endswith('jpg'):im=cv2.imread(D+f)
    else:c=cv2.VideoCapture(D+f);c.set(1,int(round(t0*c.get(5)))+k);im=c.read()[1]
    ih,iw=im.shape[:2];cw=w*iw;ch=cw*h/W;y=y0*ih
    if y+ch>ih:ch=ih-y;c2=ch*W/h;x0+=(cw-c2)/2/iw;cw=c2
    im=im[int(y):int(y+ch),int(x0*iw):int(x0*iw+cw)]
    K=np.ascontiguousarray(cv2.cvtColor(im,4).astype('f4').transpose(2,0,1)/255);m=ncnn.Mat(K).clone()
    ex=n.create_extractor();ex.input(n.input_names()[0],m);o=np.array(ex.extract(n.output_names()[0])[1])
    o=cv2.cvtColor((np.clip(o.transpose(1,2,0),0,1)*255+.5).astype('u1'),4)
    cv2.imwrite(D+f'u/{name}_{k:03d}.jpg',cv2.resize(o,(W,h),interpolation=cv2.INTER_AREA if o.shape[1]>W else cv2.INTER_CUBIC),[1,96])
J=[(n_,k) for n_,m in M.items() for k in range(1 if m[2]==0 else int(m[9]*m[2]*30)+3)]
if __name__=='__main__':
    import os;only=sys.argv[1:];J=[j for j in J if not os.path.exists(D+f'u/{j[0]}_{j[1]:03d}.jpg')];print(len(J))
    with Pool(4,init,maxtasksperchild=6) as p:list(p.imap_unordered(job,J,chunksize=1))
