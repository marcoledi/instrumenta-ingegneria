"""Schemi dinamici con griglia comune a pianta e sezione."""
import math
BLUE='#1a4d7a';RED='#c0392b';GRAY='#69798a'
def text(c,x,y,t,**kw):return c.create_text(x,y,text=t,font=kw.pop('font',('Segoe UI',-max(9,round(12*getattr(c.winfo_toplevel(),'scale',1.))))),fill=kw.pop('fill',BLUE),**kw)
def dim(c,x,y,X,Y,label,vertical=False):
 c.create_line(x,y,X,Y,arrow='both',fill=GRAY,arrowshape=(5,6,2),tags='quota')
 if vertical:text(c,x-10,(y+Y)/2,label,angle=90)
 else:text(c,(x+X)/2,y-12,label)
def frame(c,lx,ly):
 c.delete('all');w=max(c.winfo_width(),230);h=max(c.winfo_height(),260)
 k=max(.001,min((w-110)/lx,(h-180)/ly));x=(w-lx*k)/2;y=75+(h-180-ly*k)/2
 return w,h,x,y,x+lx*k,y+ly*k,k
def rectangle(c,x,y,X,Y,**kw):c.create_rectangle(x,y,X,Y,fill=kw.pop('fill','#eef1f5'),outline='#475569',**kw)
def grid_positions(v):
 nx,ny=int(v['nx']),int(v['ny']);x0=(v['a']-(nx-1)*v['sx'])/2;y0=(v['b']-(ny-1)*v['sy'])/2
 return [x0+i*v['sx'] for i in range(nx)],[y0+j*v['sy'] for j in range(ny)]
def beam_positions(v):
 # Coordinate comuni dei bracci: x longitudinale, y trasversale.
 length=1000.;margin=min(length/4,max(v['phi']/2,10.))
 count=max(1,int((length-2*margin)//v['s'])+1)
 start=(length-(count-1)*v['s'])/2
 indexes=range(count) if count<=30 else sorted(set(round(i*(count-1)/29) for i in range(30)))
 xs=[start+i*v['s'] for i in indexes]
 n=int(v['n']);ys=[v['bi']/2+((i+1)/(n+1)-.5)*v['bi']*.8 for i in range(min(n,100))]
 return xs,ys,count

def draw_plan(c,v,mode):
 lx=v['a'] if mode=='surface' else 1000.;ly=v['b'] if mode=='surface' else v['bi']
 w,h,x,y,X,Y,k=frame(c,lx,ly);rectangle(c,x,y,X,Y)
 dim(c,x,y-25,X,y-25,('a' if mode=='surface' else 'L')+f' = {lx:g} mm')
 dim(c,X+37,y,X+37,Y,('b' if mode=='surface' else 'bi')+f' = {ly:g} mm',True)
 if mode=='surface':
  xs,ys=grid_positions(v);cut=ys[(len(ys)-1)//2]
  c.create_line(x-8,y+cut*k,X+8,y+cut*k,dash=(6,4),fill=BLUE)
  text(c,x-12,y+cut*k,'A',anchor='e');text(c,X+12,y+cut*k,'A',anchor='w')
  for j,yy in enumerate(ys):
   for i,xx in enumerate(xs):
    if j*len(xs)+i>=500:break
    r=max(2,min(6,v['phi']*k/2));c.create_oval(x+xx*k-r,y+yy*k-r,x+xx*k+r,y+yy*k+r,fill=RED,outline=RED,tags='spinotto_pianta')
  if len(xs)>1:dim(c,x+xs[0]*k,Y+27,x+xs[1]*k,Y+27,f'sx = {v["sx"]:g}')
  if len(ys)>1:dim(c,x-22,y+ys[0]*k,x-22,y+ys[1]*k,f'sy = {v["sy"]:g}',True)
  caption=f'{len(xs)} colonne × {len(ys)} righe = {int(v["n"])} spinotti'
  if v['n']>500:caption+=' (primi 500 in pianta)'
 else:
  xs,ys,count=beam_positions(v)
  cut=xs[(len(xs)-1)//2]
  c.create_line(x+cut*k,y-8,x+cut*k,Y+8,dash=(6,4),fill=BLUE)
  text(c,x+cut*k,y-11,'A',anchor='s');text(c,x+cut*k+10,Y-10,'A',anchor='w')
  for xx in xs:
   for yy in ys:
    r=max(2,min(6,v['phi']*k/2))
    c.create_oval(x+xx*k-r,y+yy*k-r,x+xx*k+r,y+yy*k+r,fill=RED,outline=RED,tags='braccio_pianta')
  if count>1 and count<=30:dim(c,x+xs[0]*k,Y+27,x+xs[1]*k,Y+27,f's = {v["s"]:g} mm')
  else:text(c,w/2,Y+26,f'Passo assegnato s = {v["s"]:g} mm')
  caption=f'Vista superiore: {v["n"]:g} bracci per posizione · L = 1000 mm'
  if count>30 or v['n']>100:caption+=' (rappresentazione parziale)'
 ay=Y+56;c.create_line(x,ay,X,ay,fill=BLUE,width=2,arrow='last');text(c,(x+X)/2,ay+15,f'VEd = {v["VEd"]:g} kN')
 text(c,w/2,22,caption,width=max(100,w-20))
def draw_section(c,v,mode,result):
 if mode=='beam':return draw_beam_section(c,v,result)
 lx=v['a'];ly=lx*.55
 w,h,x,y,X,Y,k=frame(c,lx,ly);mid=(y+Y)/2
 rectangle(c,x,y,X,mid,fill='#d9e0e8');rectangle(c,x,mid,X,Y)
 c.create_line(x,mid,X,mid,fill=BLUE,width=2,dash=(7,4));dim(c,x,y-25,X,y-25,f'a = {lx:g} mm')
 xs,_=grid_positions(v);length=(Y-y)*.30;angle=math.radians(v['alpha']);dx=length*math.cos(angle);dy=length*math.sin(angle)
 for xx in xs:c.create_line(x+xx*k-dx,mid+dy,x+xx*k+dx,mid-dy,fill=RED,width=max(2,min(6,v['phi']*k)),tags='spinotto_sezione')
 text(c,w/2,22,f'Sezione A–A: {len(xs)} spinotti della stessa riga')
 text(c,w/2,y+14,'Secondo getto');text(c,w/2,Y-14,'Primo getto')
 c.create_line(x,mid-23,X,mid-23,fill=BLUE,width=2,arrow='last')
 text(c,w/2,Y+35,f'Interfaccia · ϕ {v["phi"]:g} mm · α {v["alpha"]:g}°')
 text(c,w/2,Y+57,f'VEd = {v["VEd"]:g} kN')
def draw_beam_section(c,v,result):
 bi=v['bi'];slab=v['h'];beam=max(slab*4,bi*1.15);width=bi*1.24;total=slab+beam
 w,h,x,y,X,Y,k=frame(c,width,total);center=(x+X)/2;inter=y+slab*k
 rectangle(c,x,y,X,inter,fill='#d9e0e8')
 flange=beam*.18;foot=beam*.20;web=bi*.18;bottom=bi*.65
 pts=[(-bi/2,0),(bi/2,0),(bi/2,flange),(web/2,flange*1.4),(web/2,beam-foot*1.4),(bottom/2,beam-foot),(bottom/2,beam),(-bottom/2,beam),(-bottom/2,beam-foot),(-web/2,beam-foot*1.4),(-web/2,flange*1.4),(-bi/2,flange)]
 c.create_polygon(*[q for u,z in pts for q in (center+u*k,inter+z*k)],fill='#edf0f3',outline=GRAY,tags='trave_cap')
 c.create_line(center-bi*k/2,inter,center+bi*k/2,inter,fill=BLUE,dash=(6,4),width=2)
 # Una posizione lungo x, vista in sezione trasversale: n bracci efficaci attraversanti.
 _,ys,_=beam_positions(v);ang=math.radians(v['alpha']);length=min(slab*.65,beam*.25)*k
 for pos in ys:
  xx=center+(pos-bi/2)*k
  c.create_line(xx-length*math.cos(ang),inter+length*math.sin(ang),xx+length*math.cos(ang),inter-length*math.sin(ang),fill=RED,width=2,tags='braccio_staffa')
 dim(c,center-bi*k/2,y-24,center+bi*k/2,y-24,f'bi = {bi:g} mm')
 text(c,w/2,20,'Sezione trasversale A–A · una posizione di staffatura',width=w-20)
 text(c,w/2,inter+beam*k*.60,'Trave in c.a.p.\nprimo getto')
 text(c,w/2,Y+28,f'Rosso: {v["n"]:g} bracci efficaci per passo s = {v["s"]:g} mm',width=max(100,w-15))
