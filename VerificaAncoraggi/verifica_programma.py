"""Regression and boundary checks; optionally test the actual Tk interface."""
import json,math,os,tempfile,zipfile
from calc_engine import calculate,InputError
from campi import DEFAULT_INPUTS,resource_path

def run(gui=False):
    with open(resource_path('regressione.json'),encoding='utf-8') as f:expected=json.load(f)
    # R013-1: il foglio di riferimento conta l'armatura a taglio come presente; dalla correzione
    # del 20/12/2026 è attiva solo se scelta (SI) o necessaria (AUTO), quindi la si impone qui.
    result=calculate({'armatura_V':'SI'},reference=True)
    for key,value in expected.items():assert math.isclose(result['get'](key),value,rel_tol=1e-11,abs_tol=1e-9),(key,value,result['get'](key))
    assert calculate()['status']=='VERIFICA NON SODDISFATTA'
    assert calculate()['warnings']
    assert math.isclose(calculate({'alphaV':90})['get']('s2_B44'),2)
    assert math.isclose(calculate({'alphaV':45})['get']('s2_B44'),1/math.sqrt(.625))
    for changes in ({'fck':0},{'hef':450},{'n1':1.5},{'sx':0},{'alphaV':91},{'NEd_g':-1},{'fuk':float('nan')},{'barra':'M99'},{'s2_Taglio_con_braccio_di_leva':'SI'},{'s2_Correzione_grout__7_36':'SI','s2_tgrout':20},{'k11':0},{'s3_nre_N':31},{'sx':1000}):
        try:calculate(changes)
        except InputError:pass
        else:raise AssertionError(changes)
    no_load=calculate({'NEd_max':0,'NEd_g':0,'VEd_max':0,'VEd_g':0,'armatura_N':'NO','armatura_V':'NO','s3_nre_N':0,'s3_nre_V':0})
    assert no_load['status']=='VERIFICA SODDISFATTA',no_load['status']
    single=calculate({'n1':1,'n2':0,'sx':0,'sy':0,'NEd_max':1,'NEd_g':1,'VEd_max':1,'VEd_g':1,'armatura_N':'NO','armatura_V':'NO','s3_nre_N':0,'s3_nre_V':0})
    assert single['status']=='VERIFICA SODDISFATTA'
    axial=calculate({'NEd_max':10,'NEd_g':20,'VEd_max':0,'VEd_g':0,'armatura_N':'NO','armatura_V':'NO','s3_nre_N':0,'s3_nre_V':0})
    assert axial['status']=='VERIFICA SODDISFATTA'
    override=calculate({'ccr_sp':450,'hmin_sp':550})
    assert override['get']('s1_B56')==450 and override['get']('s1_B57')==550
    # An action exceeding capacity must never become an admissible result.
    assert calculate({'NEd_max':500,'NEd_g':1000})['status']!='VERIFICA SODDISFATTA'
    report={ 'numeric_regressions':len(expected),'invalid_inputs':13,'zero_action':True,'single_anchor':True,'ETA_overrides':True,'inclined_shear_EC2_7_48':True }
    from relazione import esporta_relazione
    with tempfile.TemporaryDirectory(prefix='verifica_ancoraggi_',dir=os.getcwd()) as folder:
        path=os.path.join(folder,'relazione.docx');esporta_relazione(path,calculate())
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None
            xml=z.read('word/document.xml')
            assert b'<m:oMath' in xml and b'<m:sSubSup>' in xml
            assert b'EN 1992-4:2018' in xml and b'Excel' not in xml
    report['Word']=True
    if gui:
        from gui_app import AncoraggiApp,abilita_alta_risoluzione
        abilita_alta_risoluzione();app=AncoraggiApp();app.update()
        assert app.result and len(app.vars)==len(DEFAULT_INPUTS)
        assert app.notebook.index('end')==8 and app.notebook.tab(0,'text')=='Schema ancoraggi' and len(app.esito.righe)>0
        assert str(app.entries['s2_tgrout']['state'])=='disabled'
        app.vars['fck'].set('0');app.recalculate();app.update()
        assert app.result is None and not app.trees['Verifiche Trazione'].get_children()
        app.vars['fck'].set('30');app.recalculate();app.update()
        assert app.result
        app.vars['n2'].set('0');app.recalculate();app.update()
        assert str(app.entries['sy']['state'])=='disabled'
        app.load_values(DEFAULT_INPUTS);app.update()
        with tempfile.TemporaryDirectory(prefix='verifica_ancoraggi_gui_',dir=os.getcwd()) as folder:
            app.project=os.path.join(folder,'progetto.vanc');app.save()
            with open(app.project,encoding='utf-8') as f:saved=json.load(f)
            assert saved['inputs']==app.result['inputs']
            app.vars['fck'].set('35');app.recalculate();app.load_values(saved['inputs'])
            assert app.result['inputs']['fck']==30
            import gui_app
            original=gui_app.filedialog.asksaveasfilename
            path=os.path.join(folder,'risultati.csv')
            gui_app.filedialog.asksaveasfilename=lambda **kw:path
            try:app.export_csv()
            finally:gui_app.filedialog.asksaveasfilename=original
            with open(path,encoding='utf-8-sig') as f:assert 'Esito complessivo' in f.read()
        app.destroy();report['GUI']=True
        report['project_and_CSV']=True
    return report
if __name__=='__main__':print(json.dumps(run(gui=True),indent=2))
