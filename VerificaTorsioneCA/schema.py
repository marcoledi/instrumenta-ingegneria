import math
BLUE='#1a4d7a'; RED='#b64a3c'
def draw(canvas,r,longitudinal=False,scale=1.):
 canvas.delete('all')
 if r is None:return
 v=r['input']; w=max(canvas.winfo_width(),300); h=max(canvas.winfo_height(),300)
 b=v['b']; height=v['h']; font=('Segoe UI',-max(9,round(12*scale)))
 def txt(x,y,s,**kw): canvas.create_text(x,y,text=s,font=font,**kw)
 def dim(x,y,X,Y,s,vertical=False):
  canvas.create_line(x,y,X,Y,arrow='both',fill=BLUE)
  txt(x+16,(y+Y)/2,s,angle=90) if vertical else txt((x+X)/2,y-15,s)
 if longitudinal:
  length=max(4*v['s'],height); k=min((w-140)/length,(h-170)/height); x=(w-length*k)/2; y=(h-height*k)/2; X=x+length*k; Y=y+height*k
  canvas.create_rectangle(x,y,X,Y,fill='#eef1f5',outline='#475569')
  if v.get('tipo_sezione')=='Cava':
   
   for yy in [y+v['t_top']*k,Y-v['t_bottom']*k]:canvas.create_line(x,yy,X,yy,fill='#94a3b8',dash=(4,3),tags='foro')
  count=int(length/v['s'])
  for i in range(min(count,300)+1):
   xx=x+i*v['s']*k
   if xx<=X:canvas.create_line(xx,y+v['c']*k,xx,Y-v['c']*k,fill=RED,width=2)
  for yy in [y+v['c']*k,Y-v['c']*k]:canvas.create_line(x,yy,X,yy,fill=RED,width=2)
  dim(x,Y+32,x+v['s']*k,Y+32,f's = {v["s"]:g} mm'); dim(X+22,y,X+22,Y,f'h = {height:g} mm',True)
  txt(w/2,h-25,f'Staffe chiuse ϕ {v["phi_s"]:g} mm — n efficaci = {v["n_s"]:g}')
 else:
  k=min((w-160)/b,(h-200)/height); x=(w-b*k)/2; y=(h-height*k)/2; X=x+b*k; Y=y+height*k
  canvas.create_rectangle(x,y,X,Y,fill='#eef1f5',outline='#475569')
  if v.get('tipo_sezione')=='Cava':
   canvas.create_rectangle(x+v['t_left']*k,y+v['t_top']*k,X-v['t_right']*k,Y-v['t_bottom']*k,fill='white',outline='#475569',tags='foro')
   ml,mr,mt,mb=[v[a]*k/2 for a in ('t_left','t_right','t_top','t_bottom')]
  else:ml=mr=mt=mb=r['t']*k/2
  canvas.create_rectangle(x+ml,y+mt,X-mr,Y-mb,outline=BLUE,dash=(7,4),width=2,tags='linea_media')
  active=[v['phi_'+a] for a in ['top','bottom','side'] if v['n_'+a]>0]; cover=v['c']-max(active,default=0)/2-v['phi_s']/2
  o=cover*k; canvas.create_rectangle(x+o,y+o,X-o,Y-o,outline=RED,width=2)
  def bar(xx,yy,diam):
   rr=max(3,min(10,diam*k/2)); canvas.create_oval(xx-rr,yy-rr,xx+rr,yy+rr,fill=RED,outline=RED)
  for suffix,yy in [('top',y+v['c']*k),('bottom',Y-v['c']*k)]:
   n=int(v['n_'+suffix])
   for i in range(min(n,300)):
    xx=(x+X)/2 if n==1 else x+v['c']*k+i*(b-2*v['c'])*k/(n-1); bar(xx,yy,v['phi_'+suffix])
  ns=int(v['n_side']); nl=(ns+1)//2; nr=ns//2
  for n,xx in [(nl,x+v['c']*k),(nr,X-v['c']*k)]:
   for i in range(min(n,300)):bar(xx,y+v['c']*k+(i+1)*(height-2*v['c'])*k/(n+1),v['phi_side'])
  dim(x,y-32,X,y-32,f'b = {b:g} mm'); dim(X+25,y,X+25,Y,f'h = {height:g} mm',True)
  dim(x,Y+35,x+v['c']*k,Y+35,f'c = {v["c"]:g} mm')
  txt(w/2,24,'Sezione rettangolare '+v.get('tipo_sezione','Piena').lower())
  txt(w/2,h-38,(f"t sup/inf = {v['t_top']:g}/{v['t_bottom']:g} mm\nt sx/dx = {v['t_left']:g}/{v['t_right']:g} mm" if v.get('tipo_sezione')=='Cava' else 'Rosso: armature\nBlu: fibra media del profilo resistente'))
  # Freccia del momento torcente, separata dalla geometria e dalle quote.
  cx=x-45; cy=(y+Y)/2; radius=23
  canvas.create_arc(cx-radius,cy-radius,cx+radius,cy+radius,start=40,extent=280,style='arc',outline=BLUE,width=2)
  canvas.create_line(cx+radius*.76,cy+radius*.64,cx+radius*.94,cy+radius*.3,fill=BLUE,arrow='last',width=2)
  txt(cx,cy+48,f'TEd\n{v["TEd"]:g} kNm')
