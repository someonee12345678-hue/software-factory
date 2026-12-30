import unittest
from factory.quality.installation_manager import plan

S='a'*64

def item(k,v='1.0',scope='isolated',req=(),platform='any'):
    return dict(id=k,version=v,scope=scope,platform=platform,sha256=S,requires=list(req))

def inv():
    return {'platform':'android-arm64-python314','environments':{'hermes':{'pydantic':'1.0'},'folderwatch':{'pydantic':'2.0'}},'shared':{'libffi':{'manager_version':'3.8.3','runtime_version':'3.8.3','runtime_verified':True}}}

class Tests(unittest.TestCase):
    def test_dependency_order_and_coexistence(self):
        r=plan([item('pydantic','3.0',req=['libffi']),item('libffi','3.8.3','shared')],inv(),'factory-new')
        self.assertEqual(r['status'],'PLAN_ONLY');self.assertEqual([x['id'] for x in r['actions']],['libffi','pydantic']);self.assertEqual(len(r['coexisting_versions']),2)
        self.assertFalse(r['execution_authorized']);self.assertFalse(r['release_authorized'])
    def test_existing_target(self): self.assertEqual(plan([item('a')],inv(),'hermes')['status'],'BLOCK')
    def test_platform(self): self.assertEqual(plan([item('a',platform='linux-x86_64')],inv(),'new')['status'],'BLOCK')
    def test_shared_missing(self): self.assertEqual(plan([item('a',scope='shared')],inv(),'new')['actions'],[])
    def test_shared_metadata_mismatch(self):
        i=inv();i['shared']['libffi']['runtime_version']=None
        self.assertEqual(plan([item('libffi','3.8.3','shared')],i,'new')['status'],'BLOCK')
    def test_shared_unverified(self):
        i=inv();i['shared']['libffi']['runtime_verified']=False
        self.assertEqual(plan([item('libffi','3.8.3','shared')],i,'new')['status'],'BLOCK')
    def test_manager_version_mismatch(self):
        i=inv();i['shared']['libffi']['manager_version']='3.8.2'
        self.assertEqual(plan([item('libffi','3.8.3','shared')],i,'new')['status'],'BLOCK')
    def test_unresolved(self): self.assertEqual(plan([item('a',req=['b'])],inv(),'new')['status'],'BLOCK')
    def test_cycle(self): self.assertEqual(plan([item('a',req=['b']),item('b',req=['a'])],inv(),'new')['status'],'BLOCK')
    def test_duplicate(self): self.assertEqual(plan([item('a'),item('a')],inv(),'new')['status'],'BLOCK')
    def test_shared_isolated_edge(self): self.assertEqual(plan([item('libffi','3.8.3','shared',['a']),item('a')],inv(),'new')['status'],'BLOCK')
    def test_command_not_allowed(self):
        a=item('a');a['command']='rm -rf /';self.assertEqual(plan([a],inv(),'new')['status'],'BLOCK')
    def test_path_not_allowed(self): self.assertEqual(plan([item('a')],inv(),'../hermes')['status'],'BLOCK')
    def test_invalid_hash(self):
        a=item('a');a['sha256']='';self.assertEqual(plan([a],inv(),'new')['status'],'BLOCK')
    def test_deterministic(self):
        a,b=item('a'),item('b',req=['a']);self.assertEqual(plan([a,b],inv(),'new'),plan([b,a],inv(),'new'))
    def test_inventory_change(self):
        a=[item('a')];i=inv();first=plan(a,i,'new');i['environments']['hermes']['pydantic']='1.1';self.assertNotEqual(first['inventory_sha256'],plan(a,i,'new')['inventory_sha256'])
    def test_shared_block_discards_all_actions(self): self.assertEqual(plan([item('a'),item('b',scope='shared')],inv(),'new')['actions'],[])
