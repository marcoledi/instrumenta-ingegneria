import math
def theta_equilibrio(result):
    # VRsd=K_s(cotα+cotθ), VRcd=K_c(cotα+cotθ)/(1+cot²θ).
    # I coefficienti si ricavano dai valori già calcolati allo stesso angolo.
    a=result['VRsd'];b=result['VRcd'];cot=result['ctg_theta']
    if a<=0 or b<=0:return None
    q=b/a*(1+cot*cot)-1
    if q<1 or q>6.25:return None
    return math.degrees(math.atan(1/math.sqrt(q)))
