"""Elementary arithmetic helpers used by the static calculation expressions."""
import math
import re

PREFIX={'Input':'s0','Verifiche Trazione':'s1','Verifiche Taglio':'s2','Input Armatura':'s3','Sostitutive Trazione':'s4','Sostitutive Taglio':'s5'}
def _flatten(items):
    for item in items:
        if isinstance(item,(list,tuple)):yield from _flatten(item)
        else:yield item
def range_values(sheet,start,end,get):
    def coord(c):
        a,r=re.fullmatch(r'([A-Z]+)(\d+)',c).groups();n=0
        for x in a:n=n*26+ord(x)-64
        return n,int(r)
    def col(n):
        s=''
        while n:n,r=divmod(n-1,26);s=chr(65+r)+s
        return s
    c1,r1=coord(start);c2,r2=coord(end)
    return [get(f'{PREFIX[sheet]}_{col(c)}{r}') for r in range(r1,r2+1) for c in range(c1,c2+1)]
def iferror(expression,fallback):
    try:return expression()
    except (ValueError,ZeroDivisionError,IndexError):return fallback()
def fn_min(*args):return min(_flatten(args))
def fn_max(*args):return max(_flatten(args))
def fn_count(*args):return sum(isinstance(x,(int,float)) and math.isfinite(x) for x in _flatten(args))
def fn_aggregate(function,options,values,index=1):
    clean=[x for x in _flatten([values]) if isinstance(x,(int,float)) and math.isfinite(x)]
    if not clean:raise ValueError('Nessuna coordinata efficace')
    if function in (4,14):return sorted(clean,reverse=True)[int(index)-1]
    if function in (5,15):return sorted(clean)[int(index)-1]
    raise ValueError('Operazione non supportata')
def fn_index(values,index):return values[int(index)-1]
def fn_match(value,values,mode):return values.index(value)+1
def fn_roundup(value,decimals):return math.ceil(abs(value)*10**decimals)*10**(-decimals)*(1 if value>=0 else -1)
def fn_mod(a,b):return a%b
def fn_na():return float('nan')
def fn_pi():return math.pi
def fn_value(s):return float(s)
def fn_substitute(s,old,new):return s.replace(old,new)
fn_sqrt=math.sqrt
fn_abs=abs
fn_int=math.floor
fn_cos=math.cos
fn_sin=math.sin
fn_radians=math.radians
