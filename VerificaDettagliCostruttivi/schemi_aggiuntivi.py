"""Viste aggiuntive: quantità geometriche, senza nuove verifiche resistenti."""
import math
def draw_extra(c,r,view,s=1):
 if not r:return False
 typ=r['type'];p=r['inputs'];w=c.winfo_width();h=c.winfo_height()
 if min(w,h)<80:return True
 if typ not in ('Pareti','Nodi','Fondazioni superficiali','Pilastri','Pali','Travi'):return False
 font=('Segoe UI',-max(9,round(12*s)))
 def text(x,y,t,**kw):c.create_text(x,y,text=t,font=font,fill=kw.pop('fill','#1a4d7a'),**kw)
 def dim(x,y,X,Y,t):c.create_line(x,y,X,Y,fill='#1a4d7a',arrow='both');text((x+X)/2,(y+Y)/2-12*s,t)
 def fit(b,l):
  z=min(max(20,w-120*s)/b,max(20,h-100*s)/l);return z,(w-b*z)/2,(h-l*z)/2
 def rect(x,y,X,Y):c.create_rectangle(x,y,X,Y,fill='#edf1f5',outline='#8495a6')
 def bar(x,y,phi,z):
  rad=max(2*s,min(7*s,phi*z/2));c.create_oval(x-rad,y-rad,x+rad,y+rad,fill='#b64a3c',outline='#b64a3c')
 if typ=='Pareti':
  c.delete('all');length=p['h'];height=p['altezza'] if view=='long' else p['b'];z,x,y=fit(length,height);rect(x,y,x+length*z,y+height*z)
  if view=='long':
   for i in range(min(200,int(length/p['s_v'])+1)):
    xx=x+i*p['s_v']*z;c.create_line(xx,y,xx,y+height*z,fill='#b64a3c')
   for i in range(min(200,int(height/p['s_h'])+1)):
    yy=y+i*p['s_h']*z;c.create_line(x,yy,x+length*z,yy,fill='#1a4d7a')
  else:
   for i in range(min(200,int((length-2*p['c'])/p['s_v'])+1)):
    for yy in (y+(p['c']+p['phi_v']/2)*z,y+(height-p['c']-p['phi_v']/2)*z):bar(x+(p['c']+i*p['s_v'])*z,yy,p['phi_v'],z)
  dim(x,y-20*s,x+length*z,y-20*s,f'lw = {length:g} mm');text(12*s,h-18*s,'Due facce; dettagli distribuiti fuori zona dissipativa',anchor='w');return True
 if typ=='Nodi':
  c.delete('all');b=p['b'];ch=p['h'];bh=p['h_trave'];bw=p['b_trave'];cover=p['schema_c']+p['phi_st']+p['phi_long']/2;n=max(2,int(p['schema_n_trave']));nc=max(2,int(p['schema_n_pilastro']))
  text(12*s,18*s,f"c={p['schema_c']:g} mm · Interferro grafico trave={(bw-2*cover)/(n-1)-p['phi_long']:.1f} mm · pilastro={(b-2*cover)/(nc-1)-p['phi_long']:.1f} mm",anchor='w',width=w-24*s)
  if view=='long':
   z,x,y=fit(2.2*b,max(ch,bw+2*abs(p['ecc'])));cx=w/2;cy=h/2;rect(cx-b*z/2,cy-ch*z/2,cx+b*z/2,cy+ch*z/2)
   by=cy-p['ecc']*z;end=x+2.2*b*z if p['tipo_nodo']=='Interno' else cx+b*z/2
   c.create_rectangle(x,by-bw*z/2,end,by+bw*z/2,outline='#b64a3c',width=2)
   for i in range(nc):
    for yy in (cy-(ch/2-cover)*z,cy+(ch/2-cover)*z):bar(cx-(b/2-cover)*z+i*(b-2*cover)*z/max(1,nc-1),yy,p['phi_long'],z)
   text(12*s,h-18*s,f'Pianta — eccentricità {p["ecc"]:g} mm',anchor='w')
  else:
   width=2.2*b if view=='section' else ch;height=2.2*bh;z,x,y=fit(width,height);cx=w/2;cy=h/2;col=b if view=='section' else ch
   rect(cx-col*z/2,y,cx+col*z/2,y+height*z)
   end=x+width*z if p['tipo_nodo']=='Interno' or view=='side' else cx+col*z/2;rect(x,cy-bh*z/2,end,cy+bh*z/2)
   for i in range(nc):
    xx=cx-(col/2-cover)*z+i*(col-2*cover)*z/max(1,nc-1);c.create_line(xx,y,xx,y+height*z,fill='#b64a3c',width=2)
   for yy in (cy-(bh/2-cover)*z,cy+(bh/2-cover)*z):c.create_line(x,yy,end,yy,fill='#b64a3c',width=2)
   for i in range(max(1,int(bh/p['s']))+1):
    yy=cy-bh*z/2+i*p['s']*z;c.create_line(cx-col*z*.4,yy,cx+col*z*.4,yy,fill='#1a4d7a')
   text(12*s,h-18*s,f'Schema armature assegnate — c={p["schema_c"]:g} mm; Ølong={p["phi_long"]:g}',anchor='w')
  return True
 if typ in ('Pilastri','Pali') and view=='long':
  c.delete('all');b=p['b'] if typ=='Pilastri' else p['diametro'];length=min(p.get('altezza',p.get('lunghezza',1000)),max(1000,8*p['s']));z,x,y=fit(b,length);rect(x,y,x+b*z,y+length*z)
  for xx in (x+p['c']*z,x+(b-p['c'])*z):c.create_line(xx,y,xx,y+length*z,fill='#1a4d7a',width=2)
  for i in range(min(300,int(length/p['s']))+1):
   yy=y+i*p['s']*z;c.create_line(x+p['c']*z,yy,x+(b-p['c'])*z,yy,fill='#b64a3c')
  text(12*s,h-18*s,f'Elemento verticale — tratto {length:g} mm; s={p["s"]:g} mm',anchor='w');return True
 if typ=='Fondazioni superficiali' and view=='section' and p['tipo_fond']=='Trave di fondazione':
  c.delete('all');b=p['b'];hh=p['h'];z,x,y=fit(b,hh);rect(x,y,x+b*z,y+hh*z)
  off=(p['c']+p['phi_st']/2)*z
  c.create_rectangle(x+off,y+off,x+b*z-off,y+hh*z-off,outline='#b64a3c',width=2*s)
  for suffix in ('xs','xi'):
   n=int(p['n_'+suffix]);phi=p['phi_'+suffix];a=p['c']+p['phi_st']+phi/2
   yy=y+(a if suffix=='xs' else hh-a)*z
   for i in range(min(300,n)):bar(x+a*z+(b-2*a)*z*i/max(1,n-1),yy,phi,z)
  dim(x,y-20*s,x+b*z,y-20*s,f'b={b:g} mm');text(12*s,h-18*s,f"Staffe Ø{p['phi_st']:g}/{p['s_st']:g} — schema, resistenza non verificata",anchor='w');return True
 if typ=='Fondazioni superficiali' and view=='side':
  c.delete('all');length=p['lunghezza'];hh=p['h'];z,x,y=fit(length,hh);rect(x,y,x+length*z,y+hh*z)
  for suffix,col in [('xs','#b64a3c'),('xi','#1a4d7a')]:
   yy=y+(p['c'] if suffix=='xs' else hh-p['c'])*z;c.create_line(x,yy,x+length*z,yy,fill=col,width=2)
  if p['tipo_fond']=='Trave di fondazione':
   for i in range(min(300,int(length/p['s_st']))+1):
    xx=x+i*p['s_st']*z;c.create_line(xx,y+p['c']*z,xx,y+(hh-p['c'])*z,fill='#b64a3c')
  dim(x,y-20*s,x+length*z,y-20*s,f'L = {length:g} mm');text(12*s,h-18*s,'Sezione longitudinale — schema armature, non verifica resistente',anchor='w');return True
 return False

def quote_sezione(c,r,s=1):
 if not r or r['type'] not in ('Travi','Pilastri'):return
 p=r['inputs'];pts=r['geometry']['points'];gaps=[]
 for side in ('top','bottom','left','right'):
  row=sorted([q for q in pts if q[3]==side],key=lambda q:(q[0],q[1]))
  for a,b in zip(row,row[1:]):gaps.append(math.dist(a[:2],b[:2])-(a[2]+b[2])/2)
 t=f'Copriferro nominale = {p["c"]:g} mm'
 if gaps:t+=f' · Interferro minimo rappresentato = {min(gaps):.1f} mm'
 c.create_text(12*s,18*s,text=t,anchor='w',font=('Segoe UI',-max(9,round(12*s))),fill='#1a4d7a')
