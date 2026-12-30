"""Schemi vettoriali della sezione e del tratto longitudinale."""
import math
from campi import fmt
BLUE='#1a4d7a';RED='#ba493a';GREY='#eaf0f5'
def draw(c,result,unused=False):
    c.delete('all');w=c.winfo_width();h=c.winfo_height()
    if w<100 or h<100 or not result:return
    p=result['inputs'];g=result['geometry'];D=p['D'];sc=min((w-230)/D,(h*.42-60)/D)
    R=D*sc/2;cx=w*.48;cy=75+R
    def text(x,y,t,**kw):c.create_text(x,y,text=t,font=('Segoe UI',-max(9,round(13.333*getattr(c.winfo_toplevel(),'scale',1.)))),fill=BLUE,**kw)
    def dim(x1,y1,x2,y2,t,vertical=False):
        c.create_line(x1,y1,x2,y2,arrow='both',fill=BLUE,width=1)
        text((x1+x2)/2+(16 if vertical else 0),(y1+y2)/2-(0 if vertical else 12),t,angle=90 if vertical else 0)
    c.create_oval(cx-R,cy-R,cx+R,cy+R,fill=GREY,outline=BLUE,width=1.5)
    if p['tipo']=='Staffe circolari':
        rh=g['Dh']/2*sc;c.create_oval(cx-rh,cy-rh,cx+rh,cy+rh,outline=BLUE,width=max(1,p['phi_w']*sc),tags='staffa_sezione')
    reverse=bool(result.get('equilibrium') and p['MEd']<0)
    fitted=result.get('inscribed');fitted=fitted if fitted and 'xsb' in fitted else None
    if fitted:
        ss=-1 if reverse else 1;alpha=math.acos(fitted['cap_base']/(D/2));pts=[]
        for j in range(49):
            a=-alpha+2*alpha*j/48;pts.extend((cx+R*math.sin(a),cy-ss*R*math.cos(a)))
        c.create_polygon(*pts,fill='#dcebdc',outline='#4c8054',width=1,tags='calotta_compressa')
        xx=fitted['bw']*sc/2;yb=cy-ss*fitted['cap_base']*sc;yt=cy-ss*fitted['yt']*sc
        c.create_rectangle(cx-xx,min(yb,yt),cx+xx,max(yb,yt),outline='#4c8054',dash=(4,3),tags='anima_inscritta')
        yc=cy-ss*fitted['yc']*sc
        c.create_line(cx-xx,yc,cx+xx,yc,fill='#4c8054',dash=(3,2))
        c.create_line(cx-xx,yt,cx+xx,yt,fill=RED,dash=(3,2))
        dim(cx+R+76,yc,cx+R+76,yt,'z,EC2 = '+fmt(fitted['z'])+' mm',True)
    if p['tipo']=='Staffe circolari':c.tag_raise('staffa_sezione')
    yn=cy+R-p['x']*sc if reverse else cy-R+p['x']*sc;bw=g['bw']*sc
    c.create_line(cx-bw/2,yn,cx+bw/2,yn,fill=RED,dash=(6,3),width=1.5)
    if not fitted:
        c.create_line(cx-bw/2,yn,cx-bw/2,cy+R,fill='#8297a8',dash=(3,3))
        c.create_line(cx+bw/2,yn,cx+bw/2,cy+R,fill='#8297a8',dash=(3,3))
    rb=g['radius_bar']*sc;rbar=max(2,p['phi_l']*sc/2)
    for i in range(int(p['n_l'])):
        angle=2*math.pi*i/p['n_l'];xx=cx+rb*math.sin(angle);yy=cy-rb*math.cos(angle)
        active=i in fitted['selected_bars'] if fitted else (yy<yn if reverse else yy>yn) and abs(xx-cx)<=bw/2+1e-9
        c.create_oval(xx-rbar,yy-rbar,xx+rbar,yy+rbar,fill=RED if active else BLUE,outline='')
    dim(cx-R-38,cy-R,cx-R-38,cy+R,'D = '+fmt(D)+' mm',True)
    dim(cx+R+35,cy+R if reverse else cy-R,cx+R+35,yn,'x = '+fmt(p['x'])+' mm',True)
    shown_bw=fitted['bw'] if fitted else g['bw']
    dim(cx-shown_bw*sc/2,cy-R-16,cx+shown_bw*sc/2,cy-R-16,'bw = '+fmt(shown_bw)+' mm')
    text(cx,cy+R+30,str(int(p['n_l']))+' barre Ø'+fmt(p['phi_l'])+' — c = '+fmt(p['c'])+' mm')
    text(cx,cy+R+54,'Verde: calotta compressa — rosso: barre della corda tesa' if fitted else 'Barre rosse: area tesa efficace entro bw')
    # Longitudinal representation uses one common scale in x/y; section may appear slender.
    top=h*.66;left=85;length=p['Ls'];scale=min((w-175)/length,(h*.20)/D)
    end=left+length*scale;bottom=top+D*scale
    c.create_rectangle(left,top,end,bottom,fill=GREY,outline=BLUE,tags='tratto_longitudinale')
    off=(p['c']+p['phi_w']+p['phi_l']/2)*scale
    for yy in (top+off,bottom-off):c.create_line(left,yy,end,yy,fill=RED,width=2)
    if p['tipo']!='Assente':
        if p['tipo']=='Staffe circolari':
            n=min(1000,int(length/p['s'])+1)
            for i in range(n):
                xx=left+i*p['s']*scale
                c.create_line(xx,top+p['c']*scale,xx,bottom-p['c']*scale,fill=BLUE,width=1,tags='staffa_circolare')
        elif p['tipo']=='Spirale':
            # Traccia continua ritagliata alla faccia finale: nessuna staffa aggiunta.
            half=p['s']/2;count=int(length//half);step=max(1,math.ceil(count/2000))
            positions=list(range(0,count+1,step))
            if positions[-1]!=count:positions.append(count)
            pts=[]
            for i in positions:pts.extend((left+i*half*scale,top+p['c']*scale if i%2==0 else bottom-p['c']*scale))
            if count*half<length:
                fraction=(length-count*half)/half
                last=top+p['c']*scale if count%2==0 else bottom-p['c']*scale
                nxt=bottom-p['c']*scale if count%2==0 else top+p['c']*scale
                pts.extend((end,last+(nxt-last)*fraction))
            if len(pts)>=4:c.create_line(*pts,fill=BLUE,width=1.5,tags='spirale')
        if length>=p['s']:dim(left,top-14,left+p['s']*scale,top-14,'s = '+fmt(p['s'])+' mm')
    dim(left,bottom+28,end,bottom+28,'Ls = '+fmt(length)+' mm')
    c.create_line(end+25,top-12,end+25,bottom+18,arrow='last',fill=RED,width=2)
    text(end+28,bottom+43,'VEd = '+fmt(p['VEd'])+' kN',anchor='e')

