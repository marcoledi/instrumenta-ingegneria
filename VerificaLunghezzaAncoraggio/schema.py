import math
BLUE='#1a4d7a';RED='#b64a3c'
def draw(c,result,mode):
 c.delete('all');w=max(300,c.winfo_width());h=max(300,c.winfo_height());font=('Segoe UI',-max(9,round(13.333*getattr(c.winfo_toplevel(),'scale',1.))))
 def text(x,y,t,**kw):c.create_text(x,y,text=t,font=font,**kw)
 def dim(x,y,X,Y,t,vertical=False):
  c.create_line(x,y,X,Y,arrow='both',fill=BLUE)
  if vertical:text(x+17,(y+Y)/2,t,angle=90)
  else:text((x+X)/2,y-16,t)
 if not result:return
 v=result['input'];r=result['results'][mode]
 if 'error' in r:text(w/2,h/2,r['error'],width=w-60,fill=RED);return
 phi=r.get('phi_eff',v['phi']);req=r['required'];provided=r['available'];scale=(w-180)/max(req,provided,10*phi)
 x=90;X=w-70;y=100;Y=h*.47;mid=(y+Y)/2
 c.create_rectangle(x,y,X,Y,fill='#eef1f5',outline='#475569');c.create_line(x,y-15,x,Y+20,fill=BLUE,dash=(4,3));text(w/2,28,mode.replace('diritte','dritte')+' — schema longitudinale')
 bx=x+provided*scale
 if mode=='Barre con testa':
  bx=x+(X-x)*.6;c.create_line(x-35,mid,bx,mid,fill=RED,width=5);hh=min(48,r['phi_h']*scale/2);c.create_rectangle(bx-5,mid-hh,bx+5,mid+hh,fill=RED,outline=RED);text(w/2,Y+45,f'ϕh = {r["phi_h"]:.1f} mm — th = {v["head_th"]:g} mm')
 else:
  c.create_line(x-35,mid,bx,mid,fill=RED,width=5)
  if mode=='Pieghe e uncini':c.create_line(bx,mid,bx,min(Y-12,mid+45),fill=RED,width=5)
  dim(x,Y+28,bx,Y+28,f'L disponibile = {provided:g} mm')
  dim(x,y-30,x+req*scale,y-30,f'L richiesta = {req:.1f} mm')
 c.create_line(x-40,mid,x-75,mid,fill=BLUE,arrow='last',width=2);text(65,mid-35,f'Nsd\n{v["Nsd"]:g} kN')
 text(w/2,h*.56,'Geometria locale dei copriferri e dell’interferro',fill=BLUE)
 phi_actual=v['phi'];unit=min((w-210)/(2*v['cx']+v['cs']+2*phi_actual),(h*.22)/(v['cy']+2*phi_actual))
 lx=100;ly=h*.64;rx=lx+(2*v['cx']+v['cs']+2*phi_actual)*unit;bottom=ly+(v['cy']+2*phi_actual)*unit
 c.create_rectangle(lx,ly,rx,bottom,fill='#eef1f5',outline='#475569')
 cy=ly+(v['cy']+phi_actual/2)*unit;rbar=phi_actual*unit/2
 centers=[lx+(v['cx']+phi_actual/2)*unit,lx+(v['cx']+1.5*phi_actual+v['cs'])*unit]
 for xx in centers:c.create_oval(xx-rbar,cy-rbar,xx+rbar,cy+rbar,fill=RED,outline=RED)
 dim(lx,ly-20,centers[0]-rbar,ly-20,f'cx = {v["cx"]:g}')
 dim(centers[0]+rbar,bottom+25,centers[1]-rbar,bottom+25,f'cs = {v["cs"]:g} mm')
 dim(rx+25,ly,rx+25,cy-rbar,f'cy = {v["cy"]:g} mm',True)
 text(w/2,h-23,'Schema locale indicativo; mandrini e dettagli costruttivi da verificare',width=w-40)
