import numpy as np
B='/tmp/claude-0/s/093883453277/scratchpad/';D=B+'w/';W,H=1080,1350;BT=.80801
# arquivo, inicio s, fim s (fim<inicio = de tras pra frente), x0, y0, largura (fracao), altura final, ganho, lado, duracao na tela, aceleracao
M=dict(
 a_intro=('c3.mp4',21.2,23.95,.0,.03,.86,675,1.45,'A',4.05,0),  l_intro=('c5.mp4',.4,2.85,.21,.345,.74,675,1.15,'L',4.05,0),
 # x0<0: estende o fundo desfocado para os lados
 a_cat1=('c2.mp4',(267,281),0,-.12,.0,1.24,675,1.45,'A',BT,.25),  l_cat1=('c5.mp4',50.5,52.5,.06,.345,.88,675,.86,'L',BT,.35),
 a_cat2=('c3.mp4',12.4,13.6,.0,.0,.88,675,1.05,'A',BT,.35),    l_cat2=('c4.mp4',.1,1.7,.135,.0,.86,675,.88,'L',BT,.35),
 a_win1=('c3.mp4',6.2,7.45,.275,.0,.45,1350,1.1,'A',BT,.55),    a_win2=('c3.mp4',.6,2.3,.29,.0,.45,1350,.95,'V',BT,.55),
 l_win=('c4.mp4',19.75,18.85,.30,.0,.45,1350,.72,'L',BT,.55),   a_final=('c1.mp4',6.6,8.5,.275,.0,.45,1350,1.1,'A',1.75,.5))
def ramp(x,k):x=np.clip(x,0,1);return (1-k)*x+k*(1-(1-x)**3)       # rapido na batida, desacelera macio
def nout(m):return int(m[9]*60)+2
