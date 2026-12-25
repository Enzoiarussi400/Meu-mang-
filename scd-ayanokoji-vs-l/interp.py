import ncnn,cv2,numpy as np
R='/tmp/claude-0/s/093883453277/scratchpad/rife/m/flownet.'
_g={}
class Warp(ncnn.Layer):
    """rife.Warp: amostra a imagem na posicao x+fluxo"""
    def __init__(s):ncnn.Layer.__init__(s);s.one_blob_only=False
    def forward(s,bo,to,opt):
        im=np.array(bo[0]).copy();fl=np.array(bo[1]).copy();c,h,w=im.shape
        if (h,w) not in _g:_g[h,w]=np.meshgrid(np.arange(w,dtype='f4'),np.arange(h,dtype='f4'))
        X,Y=_g[h,w];X=X+fl[0];Y=Y+fl[1]
        r=np.ascontiguousarray(np.stack([cv2.remap(q,X,Y,1,borderMode=cv2.BORDER_REPLICATE) for q in im]))
        M=ncnn.Mat(r);to[0].clone_from(M);return 0
_k=[]
def _c():l=Warp();_k.append(l);return l
def _d(l):
    if l in _k:_k.remove(l)
def load(o={}):
    n=ncnn.Net();n.opt.num_threads=1;n.opt.use_packing_layout=False;n.opt.use_fp16_packed=n.opt.use_fp16_storage=n.opt.use_fp16_arithmetic=False;n.opt.use_winograd_convolution=False
    for k,v in o.items():setattr(n.opt,k,v)
    n.register_custom_layer('rife.Warp',_c,_d);assert n.load_param(R+'param')==0;n.load_model(R+'bin');return n
def mid(n,a,b,t):
    # tudo com nome: soltar um array/Mat antes do extract corrompe o resultado
    h,w=a.shape[:2];H,W=-(-h//32)*32,-(-w//32)*32
    f=lambda x:np.ascontiguousarray(cv2.copyMakeBorder(cv2.cvtColor(x,4),0,H-h,0,W-w,cv2.BORDER_REPLICATE).transpose(2,0,1).astype('f4')/255)
    A=[f(a),f(b),np.full((1,H,W),t,'f4')];Q=[ncnn.Mat(x) for x in A];Z=[q.clone() for q in Q];e=n.create_extractor()
    for k,z in enumerate(Z):e.input(f'in{k}',z)
    r,o=e.extract('out0');o=np.array(o).copy().transpose(1,2,0)[:h,:w]
    return cv2.cvtColor((np.clip(o,0,1)*255+.5).astype('u1'),4)
