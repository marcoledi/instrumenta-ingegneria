"""Geometria unica delle armature per pianta e proiezioni in sezione."""
import math

def reinforcement_geometry(result):
 p=result['inputs'];g=result['geometry'];support=result['support'];ly=g['Ly'];lx=g['Lx']
 cover=min(30.,p['h']*.1,ly*.1)
 # Coordinate dei bracci efficaci già usate dal modello di calcolo.
 points=list(g['reN']);groups={}
 for x,y in points:groups.setdefault(round(x,7),[]).append((x,y))
 u_bars=[]
 for index,legs in enumerate(groups.values(),1):
  legs=sorted(legs,key=lambda q:q[1]);x=legs[0][0]
  ya=legs[0][1];yb=legs[-1][1] if len(legs)>1 else min(ly-cover,max(ya+2*cover,p['cB']+min(p['hef']/2,p['cB']/2,p['cT']/2)))
  if yb==ya:yb=min(ly-cover,ya+2*cover)
  u_bars.append({'id':'U'+str(index),'legs':legs,'path':[(x,ya,p['s3_l1_N']),(x,ya,cover),(x,yb,cover),(x,yb,p['s3_l1_N'])],'effective':len(legs)})
 # Due bracci efficaci per staffa chiusa; il numero dispari mantiene un solo
 # braccio efficace nell'ultima staffa, l'altro resta solo costruttivo.
 count=int(p['s3_nre_V']);loops=[];nloops=math.ceil(count/2);end=p['cL']+(max(p['n1'],p['n2'])-1)*p['sx']
 anchor_x=sorted(set(q[0] for q in g['anchors']))
 for i in range(nloops):
  x=anchor_x[i%len(anchor_x)] if anchor_x else p['cL']
  zbottom=max(cover,support['h_total']-cover)
  loops.append({'id':'S'+str(i+1),'effective':min(2,count-2*i),'path':[(x,cover,cover),(x,ly-cover,cover),(x,ly-cover,zbottom),(x,cover,zbottom),(x,cover,cover)]})
 ordinary=[]
 if p['staffe_ordinarie']=='SI':
  step=p['passo_staffe_ordinarie'];number=max(1,int((lx-2*cover)//step)+1)
  indexes=range(number) if number<=200 else sorted(set(round(i*(number-1)/199) for i in range(200)))
  for i in indexes:
   x=cover+i*step;ordinary.append({'id':'O'+str(i+1),'path':[(x,cover,cover),(x,ly-cover,cover),(x,ly-cover,support['h_total']-cover),(x,cover,support['h_total']-cover),(x,cover,cover)]})
 return {'ordinary':ordinary,'u_bars':u_bars,'loops':loops,'cover_schema':cover,'n_legs':len(points),'n_shear_legs':count}
