import cv2,numpy as np,sys
from multiprocessing import Pool
f='L_vs_akiyama.mp4';BT=.6005;T0=4.545
def job(a):
    v=cv2.VideoCapture(f);v.set(1,max(0,a-1));o=[];b=[];p=None
    for i in range(max(0,a-1),min(1536,a+384)):
        ok,x=v.read()
        if not ok:break
        g=cv2.GaussianBlur(cv2.resize(cv2.cvtColor(x,6),(270,338),interpolation=3),(0,0),1.5).astype('f4')
        if p is not None and i>=a:o.append(float(abs(g-p).mean()))
        elif i==0:o.append(0.)
        if i>=a:b.append(float(g.mean()))
        p=g
    return o,b
if __name__=='__main__':
    with Pool(4) as p:r=p.map(job,range(0,1536,384))
    d=np.array(sum([x[0] for x in r],[]));b=np.array(sum([x[1] for x in r],[]));print('quadros',len(d))
    e=[]
    for k in range(32):
        c=(T0+k*BT)*60;j=np.arange(int(c)-6,int(c)+8);e.append(int(j[d[j].argmax()]-np.ceil(c-.5)))
    print('erro do corte (quadros) por batida',e)
    q=d[60:1470];print('quadros parados <.05:',int((q<.05).sum()),'| preto fora das pontas:',int((b[60:1470]<3).sum()),'| brilho medio',round(float(b[60:1470].mean()),1))
