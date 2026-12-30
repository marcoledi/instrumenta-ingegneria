"""Schemi vettoriali della geometria assegnata, senza rasterizzazione dei testi."""
import math

def num(v,dec=None):
    """Numero con la virgola decimale (regola del repository)."""
    s=f'{v:.{dec}f}' if dec is not None else f'{v:g}'
    return s.replace('.',',')

def draw(c,result,key,scale=1,zoom=1):
    c.delete('all')
    if not result:return
    p=result['inputs'];v=result['values'];w=c.winfo_width();h=c.winfo_height()
    if w<100 or h<80:return
    font=('Segoe UI',-max(9,round(12*scale)))
    def text(x,y,s,**kw):c.create_text(x,y,text=s,font=font,fill=kw.pop('fill','#10233a'),**kw)
    def dim(x1,y1,x2,y2,label):
        c.create_line(x1,y1,x2,y2,arrow='both',fill='#1a4d7a');text((x1+x2)/2,(y1+y2)/2-12*scale,label,fill='#1a4d7a')
    if key=='section':
        # Margini riservati alle scritte: sopra interferro e quota b, sotto area efficace e quota c, a sinistra quota h
        L,R,T,B=62*scale,24*scale,76*scale,92*scale
        q=min((w-L-R)/p['b'],(h-T-B)/p['h'])*zoom
        bw=p['b']*q;hh=p['h']*q;x0=L+(w-L-R-bw)/2;y0=T+(h-T-B-hh)/2
        c.create_rectangle(x0,y0,x0+bw,y0+hh,fill='#edf1f5',outline='#75889a')
        he=v['hc_eff']*q;xe=x0+(p['b']-p['beff'])*q/2;c.create_rectangle(xe,y0+hh-he,xe+p['beff']*q,y0+hh,fill='#d4e6f7',outline='')
        yy=y0+p['d']*q
        count=min(100,max(1,math.ceil(p['n1'])));offset=p['c']*q+p['phi1']*q/2
        for i in range(count):
            xx=x0+offset+(bw-2*offset)*i/max(1,count-1);rad=max(2,p['phi1']*q/2)
            c.create_oval(xx-rad,yy-rad,xx+rad,yy+rad,fill='#b54335',outline='#b54335')
        if p['n2']>0:
            for i in range(min(100,math.ceil(p['n2']))):
                xx=x0+bw*(i+1)/(math.ceil(p['n2'])+1);rad=max(2,p['phi2']*q/2)
                c.create_oval(xx-rad,yy-rad,xx+rad,yy+rad,outline='#247b40',width=2)
        if p['x']>0:
            yx=y0+p['x']*q;c.create_line(x0,yx,x0+bw,yx,dash=(5,3),fill='#1a4d7a');text(x0+5,yx-10*scale,f"x = {num(p['x'])} mm",anchor='w')
        c.create_line(x0,y0+hh+58*scale,x0+p['c']*q,y0+hh+58*scale,arrow='both',fill='#1a4d7a');text(x0,y0+hh+74*scale,f"c = {num(p['c'])} mm",anchor='w',fill='#1a4d7a')
        text(12*scale,16*scale,f"Interferro rappresentativo = {num(max(0,p['s']-max(p['phi1'],p['phi2'] if p['n2'] else 0)))} mm",anchor='w')
        dim(x0,y0-20*scale,x0+bw,y0-20*scale,f"b = {num(p['b'])} mm")
        c.create_line(x0-24*scale,y0,x0-24*scale,y0+hh,arrow='both',fill='#1a4d7a');text(x0-42*scale,y0+hh/2,f"h = {num(p['h'])} mm",angle=90)
        text(x0,y0+hh+22*scale,f"Area efficace tesa: hc,eff = {num(v['hc_eff'],1)} mm; beff = {num(p['beff'])} mm",anchor='w',fill='#1a4d7a')
    else:
        # A representative longitudinal stretch. Crack spacing is a calculated maximum,
        # not the predicted location of individual cracks.
        x0=w/2-(w-110*scale)*zoom/2;x1=w/2+(w-90*scale)*zoom/2;y0=h/2-(h-110*scale)*zoom/2;y1=h/2+(h-140*scale)*zoom/2
        if y1<=y0:return
        c.create_rectangle(x0,y0,x1,y1,fill='#edf1f5',outline='#75889a')
        yb=y1-(y1-y0)*(p['h']-p['d'])/p['h'];c.create_line(x0,yb,x1,yb,fill='#b54335',width=max(2,3*scale))
        for xx in [x0+(x1-x0)*.3,x0+(x1-x0)*.7]:
            pts=[]
            for j in range(7):pts.extend([xx+(3 if j%2 else -3)*scale,y1-j*(y1-y0)*.65/6])
            c.create_line(*pts,fill='#3b4248',width=2)
        dim(x0+(x1-x0)*.3,y1+25*scale,x0+(x1-x0)*.7,y1+25*scale,f"sr,m,cal = {num(v['sr_mean'],2)} mm")
        text(x0,y0-25*scale,'Fessure illustrative — disposizione e ampiezza non in scala',anchor='w')
