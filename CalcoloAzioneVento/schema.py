"""Grafici vettoriali Canvas: le quote e i profili seguono gli input."""
import math
from calc_engine import exposure,return_coefficient
BLUE='#1a4d7a'

def num(v,dec=None):
    """Numero con la virgola decimale; decimali adattati all'ordine di grandezza se non indicati."""
    if dec is None:
        a=abs(v);dec=0 if a>=100 or (a>=10 and abs(v-round(v))<1e-9) else 1 if a>=10 else 2
    s=f'{v:.{dec}f}'
    return s.replace('.',',').replace('-','−')

def ticks(lo,hi,n):
    """Valori 'tondi' (1, 2, 2,5, 5 × 10^k) fra lo e hi, al massimo circa n."""
    span=hi-lo
    if span<=0:return [lo]
    raw=span/max(1,n);mag=10**math.floor(math.log10(raw))
    step=next(m*mag for m in (1,2,2.5,5,10) if m*mag>=raw)
    start=math.ceil(lo/step-1e-9)*step
    return [start+i*step for i in range(int((hi-start)/step+1e-9)+1)]

def draw(c,r,key,scale=1,zoom=1):
    c.delete('all')
    if not r:return
    p=r['inputs'];v=r['values'];w=c.winfo_width();h=c.winfo_height()
    if w<150 or h<100:return
    s=scale;f=('Segoe UI',-max(9,round(12*s)));bold=('Segoe UI',-max(10,round(13*s)),'bold')
    def text(x,y,t,**kw):return c.create_text(x,y,text=t,font=kw.pop('font',f),fill=kw.pop('fill','#10233a'),**kw)
    def plot(x0,y0,x1,y1,xmin,xmax,ymin,ymax,xlab,ylab,points,marker=None,col=BLUE):
        if xmax-xmin<1e-12:xmax=xmin+1
        if ymax-ymin<1e-12:ymax=ymin+1
        def xy(x,y):return (x0+(x-xmin)/(xmax-xmin)*(x1-x0),y1-(y-ymin)/(ymax-ymin)*(y1-y0))
        # Numero di tacche limitato dallo spazio disponibile, per evitare sovrapposizioni.
        xt=ticks(xmin,xmax,max(2,min(6,int((x1-x0)/(62*s)))));yt=ticks(ymin,ymax,max(2,min(6,int((y1-y0)/(28*s)))))
        dx=max(abs(b-a) for a,b in zip(xt,xt[1:])) if len(xt)>1 else 1;dy=max(abs(b-a) for a,b in zip(yt,yt[1:])) if len(yt)>1 else 1
        decx=0 if dx>=1 and all(abs(t-round(t))<1e-9 for t in xt) else 1 if dx>=.1 else 2
        decy=0 if dy>=1 and all(abs(t-round(t))<1e-9 for t in yt) else 1 if dy>=.1 else 2
        for xx in xt:
            x=xy(xx,ymin)[0];c.create_line(x,y0,x,y1,fill='#e1e7ed');text(x,y1+12*s,num(xx,decx))
        for yy in yt:
            y=xy(xmin,yy)[1];c.create_line(x0,y,x1,y,fill='#e1e7ed');text(x0-7*s,y,num(yy,decy),anchor='e')
        c.create_rectangle(x0,y0,x1,y1,outline='#8796a4');text((x0+x1)/2,y1+30*s,xlab);text(x0,y0-12*s,ylab,anchor='w')
        pts=[]
        for x,y in points:pts.extend(xy(x,y))
        if len(pts)>=4:c.create_line(*pts,fill=col,width=max(1,2*s),smooth=False)
        if marker is not None:
            mx,my=xy(*marker);c.create_line(x0,my,x1,my,fill='#c28b36',dash=(4,3));c.create_oval(mx-4*s,my-4*s,mx+4*s,my+4*s,fill='#bd513d',outline='white')
        return xy
    if key=='returns':
        x0=55*s;x1=w-20*s;y0=26*s;y1=h-44*s
        if y1-y0<30 or x1-x0<60:return
        curve=[(tr,return_coefficient(tr)) for tr in range(5,501,2)]
        plot(x0,y0,x1,y1,0,500,.7,1.3,'Periodo di ritorno TR [anni]','cr [—]',curve,(p['period'],v['cr']))
        text(x1,y0-12*s,'cr = '+num(v['cr'],3)+' per TR = '+num(p['period']),anchor='e',fill='#bd513d')
        return
    if key=='bridge':
        draw_bridge(c,r,w,h,s,f,bold,text);return
    title=('p(z) = '+num(v['p'])+' kN/m²   z = '+num(p['z'])+' m' if key=='section' else 'ce(z) = '+num(v['ce'])+'   categoria '+p['category'])
    text(10*s,13*s,title,anchor='w',font=bold)
    x0=55*s;x1=w-25*s;y0=46*s;y1=h-46*s
    if y1-y0<30:return
    zmax=p['zmax'];zz=[i*zmax/200 for i in range(201)];zpoint=p['z']
    if key=='section':
        vals=[v['qr']*exposure(z,p['category'],p['ct'])*p['cp']*p['cd']/1000 for z in zz];mi=min([0]+vals);ma=max([0]+vals)
        if ma==mi:mi=-.1;ma=.1
        pad=(ma-mi)*.08
        plot(x0,y0,x1,y1,mi-pad,ma+pad,0,zmax,'Pressione con segno p(z) [kN/m²]','z [m]',list(zip(vals,zz)),(v['p'],zpoint),col='#aa4a39' if p['cp']<0 else BLUE)
    else:
        # Un terzo del canvas resta allo schema illustrativo, separato dal grafico.
        x1=max(x0+65*s,w*.60);curve=[(exposure(z,p['category'],p['ct']),z) for z in zz]
        plot(x0,y0,x1,y1,0,max(x for x,y in curve)*1.08,0,zmax,'Esposizione ce(z) [—]','z [m]',curve,(v['ce'],zpoint))
        bx=w*.80;by=y0;bottom=y1;bw=max(16*s,w*.05)
        c.create_rectangle(bx,by,bx+bw,bottom,fill='#e9eef3',outline='#7b8b99');c.create_line(bx-10*s,bottom,bx+bw+10*s,bottom,fill='#687c8b',width=2)
        for i in range(1,7):
            z=zmax*i/7;y=bottom-z/zmax*(bottom-by);ce=exposure(z,p['category'],p['ct']);length=12*s+18*s*ce/max(x for x,y in curve)
            if p['cp']==0:continue
            start,end=(bx-length,bx) if p['cp']>0 else (bx,bx-length)
            c.create_line(start,y,end,y,arrow='last',fill='#aa4a39' if p['cp']<0 else BLUE,width=max(1,1.5*s))
        yz=bottom-p['z']/zmax*(bottom-by);c.create_line(bx-6*s,yz,bx+bw+6*s,yz,dash=(3,2),fill='#bd513d');text(bx+bw+5*s,yz,'z',anchor='w',fill='#bd513d')
        text(bx+bw/2,bottom+16*s,'Pressione' if p['cp']>0 else 'Depressione' if p['cp']<0 else 'Azione nulla',fill=BLUE)
        text(bx+bw/2,bottom+32*s,'(schema illustrativo)')

def draw_bridge(c,r,w,h,s,f,bold,text):
    """Sezione trasversale schematica: impalcato, ingombro di barriere o traffico, elemento verticale."""
    b=r.get('bridge');p=r['inputs']
    if not b:
        text(w/2,h/2,'Calcolo del ponte disattivato',fill='#687c8b');return
    d=b['deck'];el=b.get('element') or {}
    deck_d=p['deck_d'];deck_h=p['deck_h'];htot=d['htot'];zinf=p['deck_z']
    # Scala unica in orizzontale e in verticale, con margini fissi per le scritte.
    ml,mr,mt,mb=88*s,125*s,62*s,30*s
    sc=min((w-ml-mr)/max(deck_d,1e-6),(h-mt-mb)/max(zinf+htot,1e-6))
    if sc<=0:return
    gx0=ml;gy=h-mb;X=lambda x:gx0+x*sc;Y=lambda z:gy-z*sc
    text(10*s,13*s,'fX = '+num(d['fx'])+' kN/m   d/htot = '+num(d['ratio']),anchor='w',font=bold)
    c.create_line(X(0)-20*s,gy,X(deck_d)+20*s,gy,fill='#687c8b',width=2)
    # Elemento verticale al centro (proporzioni dell'input, altezza fino all'intradosso).
    if el:
        pb=p['el_b']*sc;cx=X(deck_d/2)
        c.create_rectangle(cx-pb/2,Y(zinf),cx+pb/2,gy,fill='#dfe5eb',outline='#7b8b99')
        text(cx,gy+12*s,('pila' if 'Pila' in p['element'] else 'spalla')+' b = '+num(p['el_b'])+' m',fill='#47596b')
    c.create_rectangle(X(0),Y(zinf+deck_h),X(deck_d),Y(zinf),fill='#c9d6e3',outline='#4d6275')
    top=zinf+htot
    c.create_rectangle(X(0),Y(top),X(deck_d),Y(zinf+deck_h),fill='',outline='#bd513d',dash=(4,3))
    lab='traffico' if r['bridge'] and htot-deck_h>p['barrier_h']+1e-9 else 'barriere'
    text(X(deck_d)+6*s,Y(zinf+deck_h+(htot-deck_h)/2),lab+' '+num(htot-deck_h)+' m',anchor='w',fill='#bd513d')
    text(X(deck_d)+6*s,Y(zinf+deck_h/2),'h = '+num(deck_h)+' m',anchor='w')
    # Quote: larghezza e quota di riferimento.
    yq=Y(top)-12*s;c.create_line(X(0),yq,X(deck_d),yq,arrow='both',fill='#47596b');text(X(deck_d/2),yq-9*s,'d = '+num(deck_d)+' m',fill='#47596b')
    zr=d['zref'];c.create_line(X(0)-8*s,Y(zr),X(deck_d)+8*s,Y(zr),fill='#c28b36',dash=(2,3))
    text(X(0)-8*s,Y(zr)-3*s,'z̄ = '+num(zr)+' m',anchor='se',fill='#c28b36')
    # Freccia dell'azione orizzontale sull'impalcato.
    ya=Y(zinf+htot/2);c.create_line(X(0)-45*s,ya+14*s,X(0)-4*s,ya+14*s,arrow='last',fill=BLUE,width=max(1,2*s));text(X(0)-46*s,ya+28*s,'vento',anchor='w',fill=BLUE)
