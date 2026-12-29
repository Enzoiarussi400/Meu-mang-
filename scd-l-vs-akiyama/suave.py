"""movimento real por quadro (fluxo optico), por cena, longe dos cortes; compara quadros pares e impares"""
import cv2,numpy as np,sys
from multiprocessing import Pool
import render as r
f=sys.argv[1] if len(sys.argv)>1 else 'L_vs_akiyama_v5.mp4'
def job(j):
    a,b,k,_=r.SC[j];i0=int(np.ceil(a*60))+8;i1=int(b*60)-13
    if k=='intro':i0=100
    if k=='final':i1=1480
    v=cv2.VideoCapture(f);v.set(1,i0);p=None;m=[];G=[]
    for i in range(i0,i1):
        ok,x=v.read();g=cv2.GaussianBlur(cv2.cvtColor(cv2.resize(x,(432,540),interpolation=3),6),(0,0),1.6)
        if p is not None:
            w=cv2.calcOpticalFlowFarneback(p,g,None,.5,3,21,3,7,1.5,0);e=cv2.Sobel(g,5,1,0)**2+cv2.Sobel(g,5,0,1)**2;q=e>np.percentile(e,85);m.append(float(np.hypot(*w[q].T).mean()*2.5))
        p=g
    m=np.array(m);par=abs(m[::2].mean()-m[1::2].mean())/m.mean();return j,k,m.mean(),m.min(),float(np.median(abs(np.diff(m)))/m.mean()),par
if __name__=='__main__':
    with Pool(4) as p:R=p.map(job,range(len(r.SC)),chunksize=2)
    print('cena tipo  px/quadro  minimo  tremor  par/impar')
    for x in R:print(f'{x[0]:3d} {x[1]:5s} {x[2]:7.2f} {x[3]:7.2f} {x[4]:7.2f} {x[5]:7.2f}')
