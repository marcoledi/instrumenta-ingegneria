"""Caso analitico semplice, senza valori attesi ricavati dal motore."""
import math
from calc_engine import calculate
from campi import DEFAULTS

def verify():
 # Sezione quadrata 600: Ac=360000, u=2400, t=150, bm=hm=450.
 # Staffa phi10, quattro barre phi20; gamma=1 per rendere espliciti i prodotti.
 r=calculate(dict(DEFAULTS,b=600,h=600,c=40,fck=20,alpha_cc=1,gamma_c=1,
                  fyk=400,gamma_s=1,theta=45,phi_s=10,n_s=1,s=100,
                  phi_top=20,n_top=2,phi_bottom=20,n_bottom=2,n_side=0,
                  TEd=10,VEd=20,VRcd=200))
 expected={'Ac':360000,'u':2400,'t':150,'A':202500,'um':1800,
           'fcd':20,'fcd_red':10,'fyd':400,
           'TRcd':303.75,'TRsd':40.5*math.pi,'TRld':36*math.pi}
 for k,v in expected.items():assert math.isclose(r[k],v,rel_tol=1e-12,abs_tol=1e-10),(k,r[k],v)
 assert math.isclose(r['interaction'],10/303.75+.1,rel_tol=1e-12)
 assert r['governing']=='TRld' and r['ok']
 print('PASS: caso analitico indipendente, 12 valori e meccanismo/esito')

if __name__=='__main__':verify()
