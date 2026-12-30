"""Controlli numerici ripetibili, solo libreria standard."""
import json
import math
from pathlib import Path
from campi import DEFAULT_INPUTS
from calc_engine import calculate, InputError

def main():
    reference=json.loads(Path(__file__).with_name('regressione.json').read_text(encoding='utf-8'))
    result=calculate()
    for key,expected in reference.items():
        if key in {'s3_B7',*[f's3_B{i}' for i in range(22,35)],'s3_B47','s2_B16','s2_B17','s2_B18','s2_B19','s2_B20','s2_B21','s2_B46'}:continue
        assert math.isclose(result['values'][key],expected,rel_tol=1e-10,abs_tol=1e-8),key
    def case(**kwargs):return calculate(dict(DEFAULT_INPUTS,**kwargs))
    assert case(fck=80,Dlower=16)['values']['s0_B23']==25
    r=case(mu=4);assert math.isclose(r['values']['s2_B25'],.85) and r['values']['s3_B12']==.85  # TCI-D1: min(5; μΔ,pl) anche per la C8.7.2.8
    assert case(NEd=-100,VEd=0,classe_w='A')['values']['s0_B58']==.8
    r=case(NEd=2000);stress=2000000/(math.pi*500**2/4)
    assert math.isclose(r['values']['s1_B24'],2.5*(1-stress/17))
    assert case(tipo='Assente',NEd=-100)['summary'][1]['resistance']==0
    assert case(stato='Plasticizzate',MR1=100,MR2=200,L=3000)['values']['s2_B12']==100
    assert 'NON DISPONIBILE' in case(stato='Plasticizzate')['summary'][3]['status']
    assert case(tipo='Spirale',s=500)['values']['s0_B62']=='NON OK'
    assert case(metodo_z='Manuale',zman=300)['geometry']['z']==300
    for kwargs in [dict(D=0),dict(x=500),dict(n_l=2.5),dict(n_l=200),dict(fck=float('nan')),dict(nu=.6),dict(metodo_z='Manuale',zman=0),dict(VEd=-1)]:
        try:case(**kwargs)
        except InputError:pass
        else:raise AssertionError(kwargs)
    print('OK: regressione numerica, formule corrette, casi limite e dati invalidi.')

if __name__=='__main__':main()
