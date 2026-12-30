import unittest,math
from calc_engine import *
def vals(r):return {x['key']:x['value'] for x in r['derived']}
def check(r,k):return next(x for x in r['checks'] if x['key']==k)
class DetailsTests(unittest.TestCase):
    def test_defaults(self):
        for t,p in DEFAULT.items():
            r=calculate(t,p);self.assertTrue(r['checks']);self.assertEqual(r['failed'],sum(x['ok'] is False for x in r['checks']));self.assertTrue(all(math.isfinite(x['value']) for x in r['derived'] if isinstance(x['value'],(float,int))))
    def test_beam_general(self):
        r=calculate('Travi',DEFAULT['Travi']|{'classe':'Non dissipativo'});v=vals(r);self.assertAlmostEqual(v['d'],254);self.assertAlmostEqual(v['As,sup'],4*math.pi*16**2/4);self.assertAlmostEqual(v['Ast/m'],2*math.pi*8**2/4*10);self.assertTrue(check(r,'sdiss')['ok'] is None)
    def test_beam_outside_critical(self):
        r=calculate('Travi',DEFAULT['Travi']|{'zona':'No','phi_sup':12});self.assertFalse(check(r,'continue')['ok']);self.assertIsNone(check(r,'sdiss')['ok']);self.assertIsNotNone(check(r,'rho_min')['ok'])
    def test_column_confinement_independent(self):
        p=DEFAULT['Pilastri']|{'n_sup':2,'n_inf':2,'n_lat':0,'b':400,'h':400,'c':30,'phi_sup':20,'phi_inf':20,'phi_st':8,'s':100};r=calculate('Pilastri',p);v=vals(r)
        self.assertAlmostEqual(v['b0'],332);self.assertAlmostEqual(v['Lst'],1328);self.assertAlmostEqual(v['Σbi²'],4*304**2)
        fcd=.85*35/1.5;omega=(math.pi*8**2/4*1328)/(100*332**2)*(450/1.15)/fcd
        alpha=(1-4*304**2/(6*332**2))*(1-100/(2*332))**2
        rhs=30*5*(500000/(160000*fcd))*(450/1.15/200000)*400/332-.035
        self.assertAlmostEqual(v['ωwd'],omega);self.assertAlmostEqual(v['α'],alpha);self.assertAlmostEqual(v['RHS'],rhs);self.assertAlmostEqual(check(r,'duct')['value'],alpha*omega-rhs)
    def test_actual_ties(self):
        r=calculate('Pilastri',DEFAULT['Pilastri']);self.assertEqual(len(r['geometry']['points']),12);self.assertEqual(len(r['geometry']['ties']),4);self.assertGreater(vals(r)['ωwd'],vals(calculate('Pilastri',DEFAULT['Pilastri']|{'n_sup':2,'n_inf':2,'n_lat':0}))['ωwd'])
        for n1,n2,nlat in [(3,5,1),(4,3,3),(2,2,0)]:
            rr=calculate('Pilastri',DEFAULT['Pilastri']|{'n_sup':n1,'n_inf':n2,'n_lat':nlat});g=rr['geometry'];self.assertEqual(len(g['points']),n1+n2+2*nlat);self.assertEqual(len(g['ties']),len(set(g['ties'])))
    def test_column_missing_lateral_diameter(self):
        a=vals(calculate('Pilastri',DEFAULT['Pilastri']|{'n_lat':0,'phi_lat':4}));b=vals(calculate('Pilastri',DEFAULT['Pilastri']|{'n_lat':0,'phi_lat':40}));self.assertEqual(a['Ømin'],b['Ømin']);self.assertEqual(a['Ømax'],b['Ømax'])
    def test_column_fail_confinement(self):
        r=calculate('Pilastri',DEFAULT['Pilastri']|{'mu_phi':50});self.assertFalse(check(r,'duct')['ok']);self.assertFalse(r['ok'])
        r=calculate('Pilastri',DEFAULT['Pilastri']|{'posizione':'Altra estremità'});self.assertIsNone(check(r,'duct')['ok']);self.assertIsNotNone(check(r,'omega08')['ok'])
    def test_column_smaller_side(self):
        a=vals(calculate('Pilastri',DEFAULT['Pilastri']|{'b':600,'h':400}));self.assertEqual(a['b0'],332);self.assertEqual(a['h0'],532)
    def test_joint_declarations(self):
        p=DEFAULT['Nodi'];self.assertEqual(vals(calculate('Nodi',p))['smax'],150)
        r=calculate('Nodi',p|{'resistenza':'No'});self.assertFalse(r['ok']);self.assertEqual(check(r,'resistenza')['status'],'Da confermare')
        r=calculate('Nodi',p|{'confinato':'No'});self.assertFalse(check(r,'passo')['ok']);self.assertEqual(vals(r)['smax'],100)
    def test_shallow_actual_beam_area(self):
        p=DEFAULT['Fondazioni superficiali']|{'tipo_fond':'Trave di fondazione','b':600,'n_xs':2,'n_xi':2};r=calculate('Fondazioni superficiali',p);v=vals(r);self.assertAlmostEqual(v['Asxs'],2*area(16));self.assertAlmostEqual(v['As,min'],.002*600*500);self.assertFalse(check(r,'arm_xs')['ok']);self.assertIsNone(check(r,'arm_ys')['ok'])
    def test_shallow_soils(self):
        for soil,k in [('A',.2),('B',.3),('C',.4),('D',.6),('E→C',.4),('E→D',.6)]:self.assertAlmostEqual(vals(calculate('Fondazioni superficiali',DEFAULT['Fondazioni superficiali']|{'suolo':soil}))['Ncol'],k*1000*2.5/9.81)
        r=calculate('Fondazioni superficiali',DEFAULT['Fondazioni superficiali']|{'tipo_fond':'Plinto'});self.assertTrue(all(check(r,'arm_'+k)['ok'] is None for k in ['xs','xi','ys','yi']))
    def test_pile_strict_boundaries(self):
        for key,limit in [('ratio_normale',.45),('ratio_momento',1.5)]:
            r=calculate('Pali',DEFAULT['Pali']|{'capacita_non_esclusa':'Sì',key:limit});self.assertFalse(check(r,'normale' if key=='ratio_normale' else 'momento')['ok'])
        r=calculate('Pali',DEFAULT['Pali']|{'phi_st':6});self.assertFalse(check(r,'phi')['ok']);self.assertFalse(r['ok'])
        for pos,length in [('Testa',8000),('Profondità',4000)]:self.assertEqual(vals(calculate('Pali',DEFAULT['Pali']|{'capacita_non_esclusa':'Sì','posizione':pos}))['Lreq'],length)
    def test_invalid(self):
        for t,change in [('Travi',{'s':0}),('Pilastri',{'mu_phi':.5}),('Pilastri',{'fck':'NaN'}),('Pilastri',{'n_sup':2.5}),('Pilastri',{'c':250}),('Pali',{'n_long':500}),('Fondazioni superficiali',{'b':0}),('Nodi',{'tipo_nodo':'invalido'})]:
            with self.assertRaises(ValueError):calculate(t,DEFAULT[t]|change)
    def test_inactive_inputs(self):
        calculate('Pilastri',DEFAULT['Pilastri']|{'n_lat':0,'phi_lat':''})
        calculate('Nodi',DEFAULT['Nodi']|{'sovrapp':'No','l_req':0})
        calculate('Pali',DEFAULT['Pali']|{'lunghezza':1000,'l_zona':'errato','capacita_non_esclusa':'No'})
if __name__=='__main__':unittest.main(verbosity=2)
