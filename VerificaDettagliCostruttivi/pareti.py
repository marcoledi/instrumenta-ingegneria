"""Dettagli distribuiti di pareti fuori dalle zone dissipative, NTC 2018 §7.4.6."""
import math
def calculate_wall(p,Builder):
 if p['zona_dissipativa']=='Sì':raise ValueError('Questo modulo controlla la parete fuori zona dissipativa. Elementi di bordo e duttilità richiedono una verifica dedicata.')
 if 2*p['c']+max(p['phi_v'],p['phi_h'])>=p['b']:raise ValueError('Armature e copriferro non entrano nello spessore della parete')
 if p['h']<=4*p['b']:raise ValueError('Geometria non assimilata a parete: serve lw/bw > 4 (§7.4.4.5)')
 r=Builder('Pareti',p);v=r.val;ck=r.check
 minimum=max(200 if p['arm_inclinate']=='Sì' else 150,p['altezza']/20)
 av=2*math.pi*p['phi_v']**2/4*1000/p['s_v'];ah=2*math.pi*p['phi_h']**2/4*1000/p['s_h']
 rv=av/(1000*p['b']);rh=ah/(1000*p['b']);rmin=.005 if p['compressione_alta']=='Sì' else .002
 for k,n,value,unit in [('bw,min','Spessore minimo',minimum,'mm'),('Asv','Armatura verticale sulle due facce',av,'mm²/m'),('Ash','Armatura orizzontale sulle due facce',ah,'mm²/m'),('rho_v','Rapporto verticale',100*rv,'%'),('rho_h','Rapporto orizzontale',100*rh,'%')]:v(k,n,value,unit)
 ck('spessore','Spessore parete',p['b']/minimum,p['b']>=minimum,'bw ≥ max(150/200 mm; altezza libera/20)','§7.4.6.1.4')
 ck('verticale','Armatura verticale distribuita',rv/rmin,rv>=rmin,'ρv ≥ 0,2%; raccomandato 0,5% nelle parti con εc > 0,2%','§7.4.6.2.4')
 ck('orizzontale','Armatura orizzontale distribuita',rh/.002,rh>=.002,'ρh ≥ 0,2%','§7.4.6.2.4')
 ck('diametri','Diametro barre',max(p['phi_v'],p['phi_h'])/(p['b']/10),max(p['phi_v'],p['phi_h'])<=p['b']/10,'Ø ≤ bw/10','§7.4.6.2.4')
 ck('passi','Passo barre',max(p['s_v'],p['s_h'])/300,max(p['s_v'],p['s_h'])<=300,'Passo verticale e orizzontale ≤ 300 mm','§7.4.6.2.4')
 ck('legature','Legature per metro quadrato',p['legature']/9,p['legature']>=9,'Almeno 9 legature/m²','§7.4.6.2.4')
 ck('supporto','Assenza di appoggio in falso',int(p['appoggio_diretto']=='Sì'),p['appoggio_diretto']=='Sì','Parete non appoggiata in falso su travi/solette','§7.4.6.1.4',declaration=True)
 r.geometry=dict(p)
 r.formulas=['Asv/m = 2 (π Øv²/4) 1000/sv','Ash/m = 2 (π Øh²/4) 1000/sh','ρv,h = Asv,h/(1000 bw)']
 r.notes=['Campo: armatura distribuita su entrambe le facce fuori dalle zone dissipative. Non sono verificati elementi di bordo, duttilità, resistenza, aperture e collegamenti. Non usare l’esito come verifica completa della parete.','La presenza di parti con deformazione a compressione superiore a 0,2% proviene da analisi esterna. La raccomandazione di armatura verticale 0,5% è trattata come soglia nel controllo di questo modulo.']
 result=r.finish();result['status']='DETTAGLI DISTRIBUITI FUORI ZONA DISSIPATIVA: '+('SODDISFATTI' if result['ok'] else 'NON SODDISFATTI')
 return result
