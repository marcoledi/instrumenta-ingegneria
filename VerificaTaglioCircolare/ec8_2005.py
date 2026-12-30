"""UNI EN 1998-3:2005, Appendice A, colonne e travi circolari."""
import math

def calculate_ec8(p,geometry,FC,demand):
 primary=p['classe_el']=='Primario';ge=1.15 if primary else 1.
 fc=p['fcm']/FC/(p['gamma_c'] if primary else 1.)
 fy=p['fywm']/FC/(p['gamma_s'] if primary else 1.)
 D=p['D'];c=p['c'];phi=p['phi_w'];Dc=D-2*c-2*phi
 Ac=math.pi*Dc**2/4;As=p['n_l']*math.pi*p['phi_l']**2/4;rho=As/(math.pi*D**2/4)
 plastic=max(0,p['mu']-1);deg=1-.05*min(5,plastic);N=max(0,p['NEd'])*1000
 vn=(D-p['x'])/(2*p['Ls'])*min(N,.55*Ac*fc)/1000
 vc=.16*max(.5,100*rho)*(1-.16*min(5,p['Ls']/D))*math.sqrt(fc)*Ac/1000
 vw=0 if p['tipo']=='Assente' else math.pi/2*(math.pi*phi**2/4)/p['s']*fy*(D-2*c)/1000
 cyclic=(vn+deg*(vc+vw))/ge
 short=p['ec8_elemento']=='Colonna' and p['Ls']/D<=2
 diagonal=(4/7*(1-.02*min(5,plastic))/ge*(1+1.35*N/(Ac*fc))*(1+.45*100*rho)*math.sqrt(min(40,fc))*geometry['bw']*geometry['z']*math.sin(2*math.atan(D/(2*p['Ls'])))/1000) if short else math.inf
 supplied=p['VR_ec2_2004'];capacity=min(cyclic,diagonal,supplied) if supplied>0 else math.nan
 utilization=demand/capacity if capacity>0 else math.nan
 status='VERIFICA SODDISFATTA' if utilization<=1 else 'VERIFICA NON SODDISFATTA'
 if supplied<=0:status='DA COMPLETARE: RESISTENZA EC2:2004'
 elif short and p['metodo_z']=='Automatico 0,9d':status='STIMA PRELIMINARE: z DA EQUILIBRIO'
 if p['tipo']=='Assente':status='NON DISPONIBILE SENZA STAFFE'
 elif p['tipo']=='Spirale':status='DA VERIFICARE: APPLICABILITÀ SPIRALE'
 if p['ambito']=='Ponte':status='NON APPLICABILE: EC8-3 PER EDIFICI'
 if p['stato']=='Plasticizzate' and p['MR1']+p['MR2']<=0:status='NON DISPONIBILE: MOMENTI MANCANTI'
 return dict(FC=FC,fc=fc,fy=fy,gamma_el=ge,Dc=Dc,Ac=Ac,rho=rho,plastic=plastic,degradation=deg,VN=vn,VC=vc,VW=vw,VR_cyclic=cyclic,VR_diagonal=diagonal,VR_EC2=supplied,capacity=capacity,demand=demand,utilization=utilization,status=status,short=short)
