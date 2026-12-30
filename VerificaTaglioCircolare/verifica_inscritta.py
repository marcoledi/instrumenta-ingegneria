"""Independent equilibrium, geometry, response and search checks."""
import math
from campi import DEFAULT_INPUTS
from equilibrio import solve
from sezione_inscritta import calculate,segment

def run():
    p=dict(DEFAULT_INPUTS,metodo_z='Equilibrio N-M');e=solve(p);s=calculate(p,e)
    assert s['available'] and all(s['checks'].values())
    assert math.isclose(segment(250,0)[0],math.pi*250**2/2)
    assert math.isclose(segment(250,0)[1],2*250**3/3)
    # Reconstruct from distinct physical forces in the original circle reference.
    N=s['Fc']-s['Ft']+s['Nvd'];M=(s['Fc']*s['yc']-s['Ft']*s['yt']+s['Nvd']*s['web_mid'])/1000
    assert abs(N-p['NEd'])<1e-8 and abs(M-abs(p['MEd']))<1e-8
    assert abs(s['M_local']-(abs(p['MEd'])-p['NEd']*s['web_mid']/1000))<1e-9
    # Original prototype formula without the reference shift must differ for this asymmetric section.
    unshifted=abs(p['MEd'])*1000/s['z']+(p['VEd']*p['cot']-p['NEd'])/2
    assert abs(unshifted-s['Ft'])>1
    R=p['D']/2
    for y in (s['cap_base'],s['yt']):assert (s['bw']/2)**2+y*y<=R*R+1e-5
    bars={b['id']:b for b in s['bar_positions']}
    for i in s['selected_bars']:
        b=bars[i];assert b['y']+p['phi_l']/2<0 and abs(b['x'])+p['phi_l']/2<=s['bw']/2+1e-7
    Ac,Q=segment(R,s['cap_base'])
    for b in bars.values():
        a,q=segment(p['phi_l']/2,s['cap_base']-b['y']);Ac-=a;Q-=q+b['y']*a
    assert math.isclose(Ac,s['Ac_cap']) and math.isclose(Q/Ac,s['yc'])
    Asw=math.pi*p['phi_w']**2/4;Dh=p['D']-2*p['c']-p['phi_w'];fyw=p['fywk']/p['gamma_s']
    assert math.isclose(s['V_Rd_s'],math.pi/2*Asw/Dh/p['s']*fyw*p['cot']*s['bw']*s['z']/1000)  # (π/2) EN 1998-3 (A.14), TCI-D2
    assert math.isclose(s['V_Rd_max'],p['nu']*e['fcd']/(p['cot']+1/p['cot'])*s['bw']*s['z']/1000)
    assert s['V_min']<=p['VEd']<=s['capacity']
    fine=calculate(p,e,depth_steps=640)
    assert abs(s['utilization']-fine['utilization'])<.003
    neg=dict(p,MEd=-p['MEd']);sn=calculate(neg,solve(neg))
    assert math.isclose(s['z'],sn['z']) and math.isclose(s['Ft'],sn['Ft'])
    fail=dict(p,VEd=200);sf=calculate(fail,solve(fail))
    assert sf['status']=='VERIFICA NON SODDISFATTA' and not sf['checks']['Armatura trasversale']
    high=dict(p,VEd=10);sh=calculate(high,solve(high))
    assert not sh['available'] and 'COMPRESSIONE ELEVATA' in sh['status']
    no=dict(p,tipo='Assente');assert not calculate(no,solve(no))['available']
    sparse=dict(p,s=500);sp=calculate(sparse,solve(sparse))
    assert not sp['checks']['Armatura minima'] and sp['status']=='VERIFICA NON SODDISFATTA'
    odd=dict(p,n_l=19);so=calculate(odd,solve(odd));assert abs(so['residual_M'])<1e-8
    return True
if __name__=='__main__':print(run())
