"""Schemi vettoriali su Canvas: stessa geometria utilizzata nel calcolo."""
import math
BLUE='#1a4d7a';RED='#bd4536';GREEN='#13804d'
def draw(c,r,view,scale=1,zoom=1):
    c.delete('all');w=c.winfo_width();h=c.winfo_height()
    if not r or min(w,h)<50:return
    p=r['inputs'];g=r['geometry'];typ=r['type'];s=scale
    font=('Segoe UI',-max(9,round(12*s)))
    def label(x,y,t,**kw):return c.create_text(x,y,text=t,font=font,fill=kw.pop('fill',BLUE),**kw)
    def dim(x1,y1,x2,y2,t):
        c.create_line(x1,y1,x2,y2,arrow='both',fill=BLUE);label((x1+x2)/2,(y1+y2)/2-12*s,t)
    def fit(b,hh):
        z=min(max(20,w-140*s)/b,max(20,h-105*s)/hh)*zoom
        return z,w/2-b*z/2,h/2-hh*z/2
    from schemi_aggiuntivi import draw_extra,quote_sezione
    if draw_extra(c,r,view,scale):return
    if typ in ['Travi','Pilastri']:
        b,hh=g['b'],g['h']
        if view=='section':
            z,x,y=fit(b,hh);c.create_rectangle(x,y,x+b*z,y+hh*z,fill='#eef1f5',outline='#8897a6')
            off=(g['c']+g['st']/2)*z;c.create_rectangle(x+off,y+off,x+b*z-off,y+hh*z-off,outline=RED,width=max(1.5,2*s))
            pts=g['points']
            for i,j in g['ties']:
                a,bb=pts[i],pts[j];c.create_line(x+a[0]*z,y+(hh-a[1])*z,x+bb[0]*z,y+(hh-bb[1])*z,fill=GREEN,width=2*s)
            for xx,yy,phi,_ in pts:
                rr=max(2*s,phi*z/2);cx=x+xx*z;cy=y+(hh-yy)*z;c.create_oval(cx-rr,cy-rr,cx+rr,cy+rr,fill=BLUE,outline=BLUE)
            dim(x,y-25*s,x+b*z,y-25*s,f'b = {b:g} mm');c.create_line(x+b*z+25*s,y,x+b*z+25*s,y+hh*z,arrow='both',fill=BLUE);label(x+b*z+38*s,y+hh*z/2,f'h = {hh:g} mm',angle=90)
            quote_sezione(c,r,s)
            label(12*s,h-17*s,'Blu: barre · Rosso: staffa · Verde: legature',anchor='w')
        else:
            length=min(p.get('altezza',1000),max(1000,4*p['s']));z,x,y=fit(length,hh);c.create_rectangle(x,y,x+length*z,y+hh*z,fill='#eef1f5',outline='#8897a6')
            c.create_line(x,y+g['c']*z,x+length*z,y+g['c']*z,fill=BLUE,width=2*s);c.create_line(x,y+(hh-g['c'])*z,x+length*z,y+(hh-g['c'])*z,fill=BLUE,width=2*s)
            start=p.get('prima',p['s']/2)
            for i in range(min(500,int((length-start)/p['s'])+1)):
                xx=x+(start+i*p['s'])*z;c.create_line(xx,y+g['c']*z,xx,y+(hh-g['c'])*z,fill=RED,width=1.5*s)
            dim(x,y-25*s,x+length*z,y-25*s,f'L rappresentata = {length:g} mm');dim(x+start*z,y+hh*z+25*s,x+(start+p['s'])*z,y+hh*z+25*s,f's = {p["s"]:g} mm')
    elif typ=='Nodi':
        # Node in elevation; in plan the actual beam-axis eccentricity is visible.
        b,hh=p['b'],p['h_trave']*2.8;z,x,y=fit(max(p['b']*3,p['b_trave']+2*abs(p['ecc'])),hh)
        cx=w/2;cy=h/2;colw=p['b']*z;beamheight=p['h_trave']*z
        c.create_rectangle(cx-colw/2,y,cx+colw/2,y+hh*z,fill='#c9d3df',outline='#8798aa')
        if view=='section':
            end=w-60*s if p['tipo_nodo']=='Interno' else cx+colw/2;start=60*s
            c.create_rectangle(start,cy-beamheight/2,end,cy+beamheight/2,fill='#eef1f5',outline='#8798aa')
            for yy in range(0,max(1,int(p['h_trave']/p['s'])+1)):
                yv=cy-beamheight/2+yy*p['s']*z
                c.create_line(cx-colw*.4,yv,cx+colw*.4,yv,fill=RED,width=2*s)
            label(12*s,h-15*s,f'Staffe nodo Ø{p["phi_st"]:g} / {p["s"]:g} mm',anchor='w')
        else:
            c.delete('all');length=3*p['b'];z,x,y=fit(length,p['h']+2*abs(p['ecc'])+p['b_trave']);cx=w/2;cy=h/2
            c.create_rectangle(cx-p['b']*z/2,cy-p['h']*z/2,cx+p['b']*z/2,cy+p['h']*z/2,fill='#c9d3df',outline=BLUE)
            by=cy-p['ecc']*z;right=x+length*z if p['tipo_nodo']=='Interno' else cx+p['b']*z/2
            c.create_rectangle(x,by-p['b_trave']*z/2,right,by+p['b_trave']*z/2,outline=RED,width=2*s)
            c.create_line(x,cy,x+length*z,cy,dash=(4,3),fill=BLUE);c.create_line(x,by,right,by,dash=(4,3),fill=RED)
            label(12*s,h-15*s,f'e = {p["ecc"]:g} mm · nodo {p["tipo_nodo"].lower()}',anchor='w')
    elif typ=='Fondazioni superficiali':
        b,L,hh=p['b'],p['lunghezza'],p['h']
        if view=='section':
            z,x,y=fit(b,hh);c.create_rectangle(x,y,x+b*z,y+hh*z,fill='#eef1f5',outline='#8798aa');c.create_line(x,y+p['c']*z,x+b*z,y+p['c']*z,fill=RED,width=2*s);c.create_line(x,y+(hh-p['c'])*z,x+b*z,y+(hh-p['c'])*z,fill=BLUE,width=2*s)
            dim(x,y-25*s,x+b*z,y-25*s,f'b = {b:g} mm');label(x+b*z/2,y+hh*z+22*s,f'h = {hh:g} mm; c = {p["c"]:g} mm')
        else:
            z,x,y=fit(b,L);c.create_rectangle(x,y,x+b*z,y+L*z,fill='#eef1f5',outline='#8798aa')
            for suffix,col,dash in [('s',RED,(4,2)),('i',BLUE,())]:
                for direction in ['x','y']:
                    n=p['n_'+direction+suffix];offset=p['c']+p['phi_'+direction+suffix]/2;dimn=b if direction=='x' else L
                    for i in range(n):
                        a=offset+(dimn-2*offset)*i/max(1,n-1)
                        line=(x+a*z,y+p['c']*z,x+a*z,y+(L-p['c'])*z) if direction=='x' else (x+p['c']*z,y+a*z,x+(b-p['c'])*z,y+a*z)
                        c.create_line(*line,fill=col,dash=dash,width=1.5*s)
            dim(x,y-25*s,x+b*z,y-25*s,f'b = {b:g} mm');label(10*s,h-15*s,f'L = {L:g} mm · Rosso: superiore · Blu: inferiore',anchor='w')
    else:
        D=p['diametro']
        if view=='section':
            z,x,y=fit(D,D);c.create_oval(x,y,x+D*z,y+D*z,fill='#eef1f5',outline='#8798aa');rr=(D/2-p['c']-p['phi_st']/2)*z;cx=x+D*z/2;cy=y+D*z/2;c.create_oval(cx-rr,cy-rr,cx+rr,cy+rr,outline=RED,width=2*s)
            rad=(D/2-p['c']-p['phi_st']-p['phi_long']/2)*z
            for i in range(p['n_long']):
                ang=2*math.pi*i/p['n_long'];xx=cx+rad*math.cos(ang);yy=cy+rad*math.sin(ang);rr=max(2*s,p['phi_long']*z/2);c.create_oval(xx-rr,yy-rr,xx+rr,yy+rr,fill=BLUE,outline=BLUE)
            dim(x,y-25*s,x+D*z,y-25*s,f'D = {D:g} mm');label(10*s,h-15*s,f'{p["n_long"]} Ø{p["phi_long"]:g} · Staffe Ø{p["phi_st"]:g}',anchor='w')
        else:
            # Longitudinal detail, explicitly a portion, to keep the pitch readable.
            length=min(p['lunghezza'],max(1000,8*p['s']));z,x,y=fit(length,D);c.create_rectangle(x,y,x+length*z,y+D*z,fill='#eef1f5',outline='#8798aa')
            for xx in [x+p['c']*z,x+(length-p['c'])*z]:pass
            c.create_line(x,y+p['c']*z,x+length*z,y+p['c']*z,fill=BLUE,width=2*s);c.create_line(x,y+(D-p['c'])*z,x+length*z,y+(D-p['c'])*z,fill=BLUE,width=2*s)
            for i in range(int(length/p['s'])+1):
                xx=x+i*p['s']*z;c.create_line(xx,y+p['c']*z,xx,y+(D-p['c'])*z,fill=RED,width=1.5*s)
            dim(x,y-25*s,x+length*z,y-25*s,f'Tratto rappresentato = {length:g} mm');label(10*s,h-15*s,f's = {p["s"]:g} mm · Lunghezza totale palo = {p["lunghezza"]:g} mm',anchor='w')
