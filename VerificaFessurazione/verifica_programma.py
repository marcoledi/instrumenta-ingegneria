"""Regressioni numeriche, limiti e dati invalidi. Eseguire con Python 3."""
import unittest,math
from calc_engine import calculate,DEFAULT,TYPES
from monitor_dpi import scala_monitor,rettangolo_finestra
T=TYPES[0]

class Verifiche(unittest.TestCase):
    def run_case(self,**kw):return calculate(T,dict(DEFAULT[T],**kw))
    def test_caso_indipendente(self):
        # As=400π; hc=150; rho=400π/45000; kfl=.7; kcurv=400/350.
        r=self.run_case(b=300,h=500,d=450,c=40,beff=300,n1=4,phi1=20,s=70,x=100,sigma=200,fck=30,kE=30000/38**(1/3),tensile='Assegnata',fct_eff=3)
        v=r['values'];rho=400*math.pi/45000
        self.assertAlmostEqual(v['As'],400*math.pi)
        self.assertAlmostEqual(v['hc_eff'],150)
        self.assertAlmostEqual(v['Ecm'],30000)
        strain=max((200-.4*3/rho*(1+200000/30000*rho))/200000,.6*200/200000)
        spacing=min(60+.7*.9*20/(7.2*rho),1.3*400/1.7)
        self.assertAlmostEqual(v['wk'],1.7*(400/350)*spacing*strain,places=12)
    def test_caso_iniziale(self):
        self.assertAlmostEqual(self.run_case()['values']['wk'],.1407332739500927,places=12)
    def test_kt(self):
        for duration,stage,expected in [('Breve / istantaneo','Stabilizzata',.6),('Lunga / ripetuto','Formazione',.6),('Lunga / ripetuto','Stabilizzata',.4)]:
            self.assertEqual(self.run_case(duration=duration,stage=stage)['values']['kt'],expected)
    def test_limite_spaziatura(self):
        v=self.run_case(n1=1,beff=1000,s=150)['values'];self.assertAlmostEqual(v['sr_mean'],v['sr_cap'])
    def test_carichi_e_aderenza(self):
        self.assertGreater(self.run_case(sigma=300)['values']['wk'],self.run_case()['values']['wk'])
        self.assertGreater(self.run_case(bond='Scadente')['values']['wk'],self.run_case()['values']['wk'])
    def test_diametro_equivalente(self):
        v=self.run_case(n2=2,phi2=12)['values'];self.assertAlmostEqual(v['phi_eq'],(6.67*16**2+2*12**2)/(6.67*16+2*12))
    def test_trazione_uniforme(self):
        r=self.run_case(type='Trazione uniforme',x='non usato');v=r['values'];self.assertEqual(v['kfl'],1);self.assertEqual(v['kcurv'],1);self.assertIsNone(v['sr_cap']);self.assertEqual(v['sr_mean'],v['sr0'])
    def test_generale(self):
        v=self.run_case(type='Flessione con N',x=-100,xg=-200)['values'];self.assertAlmostEqual(v['kcurv'],400/360);self.assertAlmostEqual(v['kfl'],.5*(1+380/500))
    def test_alta_resistenza(self):self.assertAlmostEqual(self.run_case(fck=70)['values']['fctm'],1.1*70**(1/3))
    def test_zero_trazione(self):self.assertEqual(self.run_case(sigma=0)['values']['wk'],0)
    def test_precisione_esito(self):
        wk=self.run_case()['values']['wk'];self.assertTrue(self.run_case(wlim=wk)['ok']);self.assertFalse(self.run_case(wlim=wk-1e-10)['ok'])
    def test_snervamento(self):self.assertFalse(self.run_case(sigma=451,wlim=10)['ok'])
    def test_valori_invalidi(self):
        for patch in [dict(Es=0),dict(sigma='nan'),dict(h='inf'),dict(n1=0),dict(d=300),dict(x=260),dict(x=0),dict(n2=1,phi2=0),dict(beff=1001),dict(c=40),dict(fck=100),dict(type='Flessione con N',xg=290),dict(s=300,n1=2,beff=1000)]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):self.run_case(**patch)
    def test_inattivi(self):self.run_case(xg='',fct_eff='',phi2='')
    def test_virgola(self):self.assertAlmostEqual(self.run_case(sigma='148,0')['values']['wk'],self.run_case()['values']['wk'])
    def test_monitor(self):
        for dpi,work in [(96,(0,0,1920,1040)),(192,(-1280,0,0,720)),(144,(0,0,2560,1400))]:
            scale=scala_monitor(dpi,work);rect=rettangolo_finestra((100,100,1540,1000),work,scale)
            self.assertGreater(scale,0);self.assertGreaterEqual(rect[0],work[0]);self.assertGreaterEqual(rect[1],work[1])
if __name__=='__main__':unittest.main(verbosity=2)
