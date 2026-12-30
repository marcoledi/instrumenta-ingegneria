"""Schemi vettoriali: pianta, sezione x e sezione y da una geometria comune."""
import math
def fmt(value):
 return format(float(value), '.10g').replace('.', ',')
from geometria_armature import reinforcement_geometry
BLUE='#1a4d7a';GRAY='#7c8998';RED='#b53c36';GREEN='#218556'

def draw(canvas,result,reinforcement=False,scale=1.):
 canvas.delete('all')
 if not result:return
 p=result['inputs'];g=result['geometry'];support=result['support'];bars=reinforcement_geometry(result)
 w=max(canvas.winfo_width(),500);h=max(canvas.winfo_height(),480)
 fs=max(8,round(11*scale));font=('Segoe UI',-fs);small=('Segoe UI',-max(8,round(10*scale)));title=('Segoe UI',-max(9,round(12*scale)),'bold')
 lx,ly=g['Lx'],g['Ly'];ht=support['h_total'];hn=support['h_new']
 def text(x,y,s,**kw):return canvas.create_text(x,y,text=s,font=kw.pop('font',font),fill=kw.pop('fill',BLUE),**kw)
 def line(*v,**kw):return canvas.create_line(*v,fill=kw.pop('fill',GRAY),width=kw.pop('width',1),**kw)
 def dim(x,y,X,Y,label,vertical=False,tags='quota'):
  line(x,y,X,Y,arrow='both',arrowshape=(5,6,2),tags=tags)
  if vertical:text(x-7,(y+Y)/2,label,angle=90,tags=tags)
  else:text((x+X)/2,y-10,label,font=small,tags=tags)
 def frame(x,y,X,Y,label):
  canvas.create_rectangle(x,y,X,Y,outline='#d0d7e0',fill='white',tags='riquadro')
  text(x+10,y+15,label,font=title,anchor='w')
 # Sezioni affiancate sopra, pianta sotto e legenda in un'area riservata.
 split=min(w-210,max(260,w*getattr(canvas,'section_ratio',.66)));mid=min(h-260,max(190,h*getattr(canvas,'plan_ratio',.48)))
 canvas.schema_dividers=(split,mid)
 legend_width=max(150,round(160*scale));legend_left=w-legend_width
 frame(6,6,split-4,mid-4,'SEZIONE X - x z (A A)')
 frame(split+4,6,w-6,mid-4,'SEZIONE Y - y z (B B)')
 frame(6,mid+4,w-6,h-6,'PIANTA - x y')
 left=58;right=legend_left-38;top=mid+60;bottom=h-78
 # Piccolo scostamento grafico delle staffe locali: non modifica geometria di calcolo.
 stirrup_offset=(float(p['barra'][1:])+p['s3_re_V'])/2+2
 k=max(.001,min((right-left)/lx,(bottom-top)/ly));x0=(left+right-lx*k)/2;y0=(top+bottom-ly*k)/2
 def xy(x,y):return x0+x*k,y0+(ly-y)*k
 a,b=xy(0,ly);c,d=xy(lx,0)
 canvas.create_rectangle(a,b,c,d,fill='#edf1f5',outline=BLUE,tags='cordolo_pianta')
 cr=result['values']['s1_B15'];end=p['cL']+(int(p['n1'])-1)*p['sx']
 xx,yy=xy(max(0,p['cL']-cr),min(ly,p['cB']+cr));XX,YY=xy(min(lx,end+cr),max(0,p['cB']-cr))
 canvas.create_rectangle(xx,yy,XX,YY,outline='#bc8131',dash=(5,3),tags='cono')
 for i,(x,y,row) in enumerate(g['anchors'],1):
  xx,yy=xy(x,y);r=max(3,min(6,float(p['barra'][1:])*k/2))
  canvas.create_oval(xx-r,yy-r,xx+r,yy+r,fill=BLUE if row==1 else GRAY,outline='white',tags=('ancorante','pianta'))
  if len(g['anchors'])<=12:text(xx+5,yy-9,str(i),font=small,anchor='sw')
 if reinforcement:
  for ordinary in bars['ordinary']:
   x=ordinary['path'][0][0];line(*xy(x,bars['cover_schema']),*xy(x,ly-bars['cover_schema']),fill=GRAY,dash=(3,3),tags=('staffa_ordinaria',ordinary['id'],'pianta'))
  for u in bars['u_bars']:
   path=u['path'];x=path[0][0];ya=path[0][1];yb=path[-1][1]
   line(*xy(x,ya),*xy(x,yb),fill=GREEN,width=2,tags=('U',u['id'],'pianta'))
   for xx,yy in u['legs']:
    X,Y=xy(xx,yy);canvas.create_oval(X-3,Y-3,X+3,Y+3,fill=GREEN,outline=GREEN,tags=('braccio_N',u['id'],'pianta'))
   if u['effective']==1:
    X,Y=xy(x,yb);canvas.create_oval(X-3,Y-3,X+3,Y+3,outline=GRAY,tags=('braccio_noncomputato',u['id'],'pianta'))
  for loop in bars['loops']:
   x=loop['path'][0][0]+stirrup_offset;line(*xy(x,bars['cover_schema']),*xy(x,ly-bars['cover_schema']),fill=RED,width=2,tags=('staffa',loop['id'],'pianta'))
 # Quote di ogni catena allineate sulla medesima linea.
 chain=[(0,'cL'),(p['cL'],None)]
 if max(p['n1'],p['n2'])>1:chain.append((p['cL']+(max(p['n1'],p['n2'])-1)*p['sx'],None))
 chain.append((lx,None))
 xfirst,_=xy(p['cL'],0);xlast,_=xy(p['cL']+(max(p['n1'],p['n2'])-1)*p['sx'],0);qy=d+24
 dim(a,qy,xfirst,qy,'cL '+fmt(p['cL']))
 if xlast>xfirst:dim(xfirst,qy,xlast,qy,str(int(max(p['n1'],p['n2']))-1)+' × sx '+fmt(p['sx']))
 dim(xlast,qy,c,qy,'cR '+fmt(p['cR']))
 dim(a,d+49,c,d+49,'Lx '+fmt(lx))
 upper=p['cB']+(p['sy'] if p['n2'] else 0);_,yu=xy(0,upper);_,yf=xy(0,p['cB']);qx=a-22
 dim(qx,b,qx,yu,'cT '+fmt(p['cT']),True)
 if p['n2']:dim(qx,yu,qx,yf,'sy '+fmt(p['sy']),True)
 dim(qx,yf,qx,d,'cB '+fmt(p['cB']),True)
 dim(c+24,b,c+24,d,'Ly '+fmt(ly),True)
 # Assi dei tagli A A e B B, identici per entrambi gli schemi.
 aa=p['cB'];bb=p['cL']+(max(p['n1'],p['n2'])-1)*p['sx']/2
 line(*xy(0,aa),*xy(lx,aa),dash=(5,4));text(a-7,xy(0,aa)[1],'A',anchor='e',font=small);text(c+7,xy(lx,aa)[1],'A',anchor='w',font=small)
 line(*xy(bb,0),*xy(bb,ly),dash=(5,4));text(xy(bb,ly)[0],b-10,'B',font=small);text(xy(bb,0)[0],d-9,'B',font=small)
 ax,ay=xy(bb,upper);angle=math.radians(p['alphaV']);ln=min(32,max(18,ly*k*.25))
 line(ax,ay-6,ax+ln*math.sin(angle),ay-6-ln*math.cos(angle),fill=RED,width=2,arrow='last');text(ax+10,ay-ln-13,'VEd,g',font=small,fill=RED,anchor='w')
 def section(bounds,axis):
  bx,by,bX,bY=bounds;length=lx if axis==0 else ly
  # Quote e didascalie sono esterne alla geometria.
  ksec=max(.001,min((bX-bx-92)/length,(bY-by-96)/ht));sx0=(bx+bX-length*ksec)/2;ztop=by+54;sr=sx0+length*ksec;zb=ztop+ht*ksec
  def xz(point):return sx0+point[axis]*ksec,ztop+point[2]*ksec
  canvas.create_rectangle(sx0,ztop,sr,ztop+hn*ksec,fill='#edf1f5',outline=BLUE,tags=('cordolo_nuovo','sezione'))
  if support['existing']:
   canvas.create_rectangle(sx0,ztop+hn*ksec,sr,zb,fill='#e3d9c8',outline=GRAY,tags=('cordolo_esistente','sezione'))
   line(sx0,ztop+hn*ksec,sr,ztop+hn*ksec,dash=(4,3),fill='#8e795e')
  coords=sorted(set(round(point[axis],7) for point in g['anchors']))
  for q in coords:
   x=sx0+q*ksec;line(x,ztop-9,x,ztop+p['hef']*ksec,fill=BLUE,width=3,tags=('ancorante','sezione'))
  if coords:canvas.create_rectangle(sx0+min(coords)*ksec-8,ztop-5,sx0+max(coords)*ksec+8,ztop,fill=GRAY,outline=BLUE)
  if reinforcement:
   for ordinary in bars['ordinary']:
    path=[q for point in ordinary['path'] for q in xz(point)];line(*path,fill=GRAY,dash=(3,3),tags=('staffa_ordinaria',ordinary['id'],'sezione_x' if axis==0 else 'sezione_y'))
   for loop in bars['loops']:
    path=[q for point in loop['path'] for q in xz((point[0]+stirrup_offset,point[1],point[2]))]
    if loop['effective']==1:
     line(*path[:6],fill=RED,width=2,tags=('staffa',loop['id'],'sezione_x' if axis==0 else 'sezione_y'))
     line(*path[4:],fill=GRAY,width=2,dash=(3,2),tags=('staffa',loop['id'],'sezione_x' if axis==0 else 'sezione_y'))
    else:line(*path,fill=RED,width=2,tags=('staffa',loop['id'],'sezione_x' if axis==0 else 'sezione_y'))
   for u in bars['u_bars']:
    path=[q for point in u['path'] for q in xz(point)]
    if u['effective']==1:
     line(*path[:6],fill=GREEN,width=2,tags=('U',u['id'],'sezione_x' if axis==0 else 'sezione_y'))
     line(*path[4:],fill=GRAY,width=2,dash=(3,2),tags=('U',u['id'],'sezione_x' if axis==0 else 'sezione_y'))
    else:line(*path,fill=GREEN,width=2,tags=('U',u['id'],'sezione_x' if axis==0 else 'sezione_y'))
  dim(sx0-23,ztop,sx0-23,zb,'h,tot '+fmt(ht),True)
  if support['existing']:
   dim(sr+20,ztop,sr+20,ztop+hn*ksec,'h '+fmt(hn),True)
   dim(sr+20,ztop+hn*ksec,sr+20,zb,'h,es '+fmt(support['h_existing']),True)
  dim(sx0,zb+22,sr,zb+22,('Lx ' if axis==0 else 'Ly ')+fmt(length))
  if axis==0:
   dim(sr+40,ztop,sr+40,ztop+p['hef']*ksec,'hef '+fmt(p['hef']),True)
   ax=(sx0+sr)/2;line(ax,ztop-9,ax,ztop-30,fill=RED,width=2,arrow='last');text(ax+10,ztop-29,'NEd,g',font=small,anchor='w',fill=RED)
  if reinforcement and axis==0:
   text((bx+bX)/2,bY-10,f"{len(bars['u_bars'])} U / {bars['n_legs']} bracci a trazione; {len(bars['loops'])} staffe locali / {bars['n_shear_legs']} bracci a taglio",font=small)
 section((6,6,split-4,mid-4),0)
 section((split+4,6,w-6,mid-4),1)
 x=legend_left+3;yy=mid+50
 text(x,yy,'LEGENDA',font=title,anchor='w');yy+=30
 legend=[('Ancoranti',BLUE)]
 if reinforcement:legend += [('U a trazione',GREEN),('Staffe locali\na taglio',RED),('Staffe ordinarie\nnon conteggiate',GRAY)]
 for label,color in legend:
  line(x,yy,x+18,yy,fill=color,width=2)
  text(x+23,yy,label,anchor='w',font=small);yy+=40 if '\n' in label else 30
 if reinforcement and p['staffe_ordinarie']=='SI':
  text(x,yy+8,'s,ord = '+fmt(p['passo_staffe_ordinarie']),anchor='w',font=small);yy+=32
 if support['existing']:text(x,yy+8,'Beige: cordolo\nesistente',anchor='w',font=small)

 # Separatori sopra i disegni: una fascia orizzontale e una verticale fra le sezioni.
 canvas.create_rectangle(6,mid-3,w-6,mid+3,fill='#c6cdd5',outline='',tags='separatore_orizzontale')
 canvas.create_rectangle(split-3,6,split+3,mid-4,fill='#c6cdd5',outline='',tags='separatore_verticale')
 line(w/2-18,mid,w/2+18,mid,fill='#66788a',width=2,tags='presa_separatore')
 line(split,mid/2-16,split,mid/2+16,fill='#66788a',width=2,tags='presa_separatore')

def install_resizers(canvas,redraw):
 """Ridimensionamento indipendente per ogni scheda, senza ricalcolare i risultati."""
 canvas.section_ratio=.66;canvas.plan_ratio=.48;canvas.drag_divider=None
 def hit(event):
  split,mid=getattr(canvas,'schema_dividers',(0,0))
  if abs(event.y-mid)<=7:return 'horizontal'
  if event.y<mid and abs(event.x-split)<=7:return 'vertical'
  return None
 def hover(event):
  kind=canvas.drag_divider or hit(event)
  canvas.configure(cursor='sb_v_double_arrow' if kind=='horizontal' else 'sb_h_double_arrow' if kind=='vertical' else '')
 def press(event):
  canvas.drag_divider=hit(event)
  if canvas.drag_divider:return 'break'
 def drag(event):
  kind=canvas.drag_divider
  if not kind:return
  if kind=='horizontal':canvas.plan_ratio=event.y/max(1,canvas.winfo_height())
  else:canvas.section_ratio=event.x/max(1,canvas.winfo_width())
  redraw();hover(event);return 'break'
 def release(event):
  canvas.drag_divider=None;hover(event)
 def reset(event):
  kind=hit(event)
  if kind=='horizontal':canvas.plan_ratio=.48
  elif kind=='vertical':canvas.section_ratio=.66
  if kind:redraw();return 'break'
 canvas.bind('<Motion>',hover);canvas.bind('<ButtonPress-1>',press)
 canvas.bind('<B1-Motion>',drag);canvas.bind('<ButtonRelease-1>',release)
 canvas.bind('<Double-Button-1>',reset)
