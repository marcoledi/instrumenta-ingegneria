"""Verifiche di regressione e di bordo, eseguibili con la libreria standard."""
import unittest,math
from calc_engine import calculate,DEFAULT,TYPES,ZONES,EXPOSURES,exposure,return_coefficient
from monitor_dpi import scala_monitor,rettangolo_finestra
T=TYPES[0]

class Verifiche(unittest.TestCase):
    # Pressione su parete con cp assegnato: ponte disattivato (VEN-01: con il ponte attivo cp deriva da G.11)
    def case(self,**kw):return calculate(T,dict(DEFAULT[T],**{'bridge':'NO',**kw}))
    def test_regressione_foglio_iniziale(self):
        # Valori del foglio Vento_DM18 salvo cr: dal 2026 (VEN-02) cr(50) = 1 come §3.3.2 NTC, quindi vr = vb e qr = 0,5·1,25·25².
        # Il foglio usava la (3.3.3) letterale (cr = 1,00073): vr 25,018 e p 0,8950 sono valori storici superati.
        v=self.case()['values'];expected={'vb0':25,'a0':750,'ks':.45,'ca':1,'vb':25,'vr':25.0,'qr':390.625,'kr':.22,'z0':.3,'zmin':8,'ce':1.6342119731764906,'p':390.625*1.6342119731764906*1.4/1000}
        for key,value in expected.items():self.assertAlmostEqual(v[key],value,places=11,msg=key)
    def test_calcolo_indipendente(self):
        # TR = 100 > 50: cr dalla (3.4d) CNR-DT 207 R1/2018.
        p=self.case(altitude=1000,period=100,z=20,ct=1.2,cp=-.8,cd=.9)
        vb=25*(1+.45*(1000/750-1));cr=.65*(1-.138*math.log(-math.log(1-1/100)));ce=.22**2*1.2*math.log(20/.3)*(7+1.2*math.log(20/.3));pressure=.5*1.25*(vb*cr)**2*ce*(-.8)*.9/1000
        self.assertAlmostEqual(p['values']['p'],pressure,places=11)
    def test_tutte_zone(self):
        for option in next(f['options'] for f in __import__('calc_engine').MODEL[T]['fields'] if f['key']=='zone'):
            z=int(option.split()[0]);v=self.case(zone=option)['values'];self.assertEqual((v['vb0'],v['a0'],v['ks']),ZONES[z][:3])
        self.assertIn('Molise',ZONES[3][3])
    def test_soglia_altitudine(self):
        self.assertEqual(self.case(altitude=750)['values']['ca'],1)
        self.assertGreater(self.case(altitude=750.01)['values']['ca'],1)
        self.case(altitude=1500)
    def test_pianoro_sotto_zmin(self):
        for cat,(_,_,zm) in EXPOSURES.items():
            self.assertEqual(exposure(0,cat),exposure(zm,cat));self.assertAlmostEqual(exposure(zm-1e-8,cat),exposure(zm+1e-8,cat),places=8)
    def test_quote_frazionarie(self):
        p=self.case(z=12.7)['values']['ce'];self.assertGreater(p,self.case(z=12)['values']['ce']);self.assertLess(p,self.case(z=13)['values']['ce'])
    def test_periodi_non_tabellati(self):
        self.assertGreater(self.case(period=53)['values']['vr'],self.case(period=50)['values']['vr']);self.assertLess(self.case(period=53)['values']['vr'],self.case(period=55)['values']['vr'])
    def test_periodi_estremi(self):
        self.case(period=5);self.case(period=500);self.assertLess(return_coefficient(5),return_coefficient(500))
    def test_cinquanta_pari_a_uno(self):
        self.assertEqual(return_coefficient(50),1.0)  # §3.3.2 NTC
        self.assertAlmostEqual(return_coefficient(49),.75*math.sqrt(1-.2*math.log(-math.log(1-1/49))),places=14)  # (3.3.3)
    def test_segno_e_zero(self):
        self.assertAlmostEqual(self.case(cp=-1.4)['values']['p'],-self.case()['values']['p'])
        self.assertEqual(self.case(cp=0)['values']['p'],0)
    def test_indipendenza_da_rugosita_descrittiva(self):self.assertEqual(self.case(roughness='D')['values']['p'],self.case(roughness='A')['values']['p'])
    def test_linearita(self):
        base=self.case()['values']['p'];self.assertAlmostEqual(self.case(cd=2)['values']['p'],2*base);self.assertAlmostEqual(self.case(rho=2.5)['values']['p'],2*base)
    def test_profili_completi(self):
        r=self.case(z=12.7,zmax=93.2,dz=7.1);points={x[0] for x in r['profiles']};self.assertTrue({0,8,12.7,93.2}<=points)
        selected=next(row for row in r['profiles'] if row[0]==12.7);self.assertEqual(selected[2],r['values']['p'])
    def test_estremi_ritorni(self):
        r=self.case(period=53,dT=17);self.assertTrue({5,50,53,500}<={x[0] for x in r['returns']})
    def test_passi_non_modificano_calcolo(self):self.assertEqual(self.case(dz=3.1,dT=12)['values'],self.case()['values'])
    def test_duecento_metri(self):self.assertGreater(self.case(z=200,zmax=200)['values']['ce'],self.case()['values']['ce'])
    def test_dati_invalidi(self):
        for patch in [dict(altitude=-1),dict(period=1),dict(period=501),dict(altitude=1501),dict(z=201),dict(z=-1),dict(z=110,zmax=100),dict(ct=0),dict(rho=0),dict(cd=0),dict(cp='nan'),dict(zmax='inf'),dict(dz=0),dict(dT=0),dict(category='VI'),dict(zone='Molise')]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):self.case(**patch)
    def test_virgola_decimale(self):self.assertEqual(self.case(cp='1,4')['values']['p'],self.case()['values']['p'])
    def test_azioni_non_esiti_resistenti(self):
        r=self.case();self.assertNotIn('SODDISFATTA',r['status']);self.assertTrue(all('status' not in row for row in r['checks']))
    def test_monitor(self):
        for dpi,work in [(96,(0,0,1920,1040)),(192,(-1280,0,0,720)),(144,(0,0,2560,1400))]:
            s=scala_monitor(dpi,work);x,y,w,h=rettangolo_finestra((100,100,1540,1000),work,s);self.assertGreater(s,0);self.assertGreaterEqual(x,work[0]);self.assertGreaterEqual(y,work[1]);self.assertLessEqual(x+w,work[2]);self.assertLessEqual(y+h,work[3])
if __name__=='__main__':unittest.main(verbosity=2)
