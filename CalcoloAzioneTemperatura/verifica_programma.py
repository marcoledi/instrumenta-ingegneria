import unittest,math
from calc_engine import *
class ThermalTests(unittest.TestCase):
    def test_zones(self):
        for prov,z in PROVINCE.items():
            zz,lo,hi=climate(prov,1000);self.assertEqual(z,zz);self.assertAlmostEqual(lo,[-19,-14,-15,-11][z-1]);self.assertAlmostEqual(hi,[36,40,41.7,40][z-1])
    def test_bridge_matrix(self):
        for j,deck in enumerate(DECKS):
            for i,surface in enumerate(SURFACES):
                r=calculate(DEFAULT|{'deck':deck,'surface':surface});v=r['values'];self.assertAlmostEqual(v['Te,min'],v['Tmin']+[-3,4,8,8][j]);self.assertAlmostEqual(v['ΔTM,heat'],[18,15,10,15][j]*HEAT[i][j]);self.assertAlmostEqual(v['ΔTM,cool'],[13,18,5,8][j]*COOL[i][j]);self.assertEqual(len(r['combinations']),8)
                self.assertAlmostEqual(r['combinations'][0][1],v['ΔTN,exp']);self.assertAlmostEqual(r['combinations'][1][1],.35*v['ΔTN,exp']);self.assertAlmostEqual(r['combinations'][0][2],.75*v['ΔTM,heat'])
    def test_buildings(self):
        for mat in ALPHA:
            for protected in ['Sì','No']:
                v=calculate(DEFAULT|{'mode':'Edifici','material':mat,'protected':protected})['values'];expected={'Acciaio':(15,25),'Calcestruzzo strutturale':(10,15),'Calcestruzzo precompresso':(10,15)}.get(mat,(None,None))[protected=='No'];self.assertEqual(v['ΔTu'],expected)
                if expected is not None:self.assertEqual(v['ΔTN'],2*expected)
                else:self.assertIsNone(v['Te,max'])
    def test_solar(self):
        for ori,values in [('Nord-Est',[0,2,4]),('Sud-Ovest / orizzontale',[18,30,42])]:
            for colour,expected in zip(['Riflettente','Chiara','Scura'],values):self.assertEqual(calculate(DEFAULT|{'mode':'Edifici','orientation':ori,'colour':colour})['values']['ΔTsol'],expected)
    def test_industrial(self):
        v=calculate(DEFAULT|{'mode':'Industriale'})['values'];self.assertEqual(v['Te,max'],80);self.assertAlmostEqual(v['Te,min'],-15.4);self.assertAlmostEqual(v['ΔTproc,+'],95.4);self.assertIsNone(v['ΔTstep'])
        self.assertEqual(calculate(DEFAULT|{'mode':'Industriale','industrial_type':'Condotta in calcestruzzo'})['values']['ΔTstep'],15)
        self.assertIsNone(calculate(DEFAULT|{'mode':'Industriale','industrial_type':'Condotta in calcestruzzo','material':'Acciaio'})['values']['ΔTstep'])
    def test_invalid(self):
        for change in [{'bridge_altitude':-1},{'bridge_t0':'nan'},{'bridge_t0':'abc'},{'bridge_province':'inesistente'},{'mode':'Industriale','process_min':90}]:
            with self.assertRaises(ValueError):calculate(DEFAULT|change)
    def test_sign_and_decimals(self):
        v=calculate(DEFAULT|{'bridge_t0':100,'bridge_altitude':'246,5'})['values'];self.assertLess(v['ΔTN,exp'],0);self.assertEqual(fmt(1.234),'1,23');self.assertEqual(fmt(None),'Non applicabile')
if __name__=='__main__':unittest.main(verbosity=2)
