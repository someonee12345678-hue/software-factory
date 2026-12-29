import hashlib
import unittest
from factory.quality.photo_backend_contract import prepare
from factory.quality.stream_replay import canonical

class BackendTests(unittest.TestCase):
    def setUp(self):
        # Synthetic graph shape, not an executable ComfyUI workflow.
        self.graph={"1":{"class_type":"EmptyLatentImage","inputs":{"width":512,"height":512,"batch_size":1}},
                    "2":{"class_type":"KSampler","inputs":{"seed":1,"steps":10,"latent_image":["1",0]}}}
        self.raw=canonical(self.graph)
        self.policy={"template_sha256":hashlib.sha256(self.raw).hexdigest(),
                     "classes":["EmptyLatentImage","KSampler"],"editable":{"1":["width","height","batch_size"],"2":["seed","steps"]}}
    def call(self,edits,raw=None,policy=None):
        return prepare(self.raw if raw is None else raw,self.policy if policy is None else policy,edits)
    def test_valid(self):
        r=self.call([{"node":"2","field":"seed","value":25}])
        self.assertEqual(r["status"],"CANDIDATE GRAPH")
        self.assertFalse(r["execution_authorized"])
        self.assertNotEqual(r["graph_sha256"],r["template_sha256"])
    def test_tamper(self):
        self.assertEqual(self.call([],self.raw+b" ")["status"],"BLOCK")
    def test_unpinned_nodes(self):
        self.assertEqual(self.call([],policy=self.policy|{"classes":["KSampler"]})["status"],"BLOCK")
    def test_bad_edits(self):
        for edit in [{"node":"2","field":"latent_image","value":1},{"node":"2","field":"seed","value":True},{"node":"2","field":"steps","value":1000},{"node":"1","field":"model","value":"remote"},{"node":"9","field":"seed","value":1}]:
            self.assertEqual(self.call([edit])["status"],"BLOCK")
    def test_duplicate(self):
        edit={"node":"2","field":"seed","value":3}
        self.assertEqual(self.call([edit,edit])["status"],"BLOCK")
    def test_combined_budget(self):
        edits=[{"node":"1","field":f,"value":v} for f,v in [("width",2048),("height",2048),("batch_size",4)]]
        self.assertEqual(self.call(edits)["status"],"BLOCK")
    def test_cycle_and_missing_link(self):
        for link in ["2","9"]:
            graph=dict(self.graph)
            graph["2"]={"class_type":"KSampler","inputs":{"seed":1,"steps":10,"latent_image":[link,0]}}
            raw=canonical(graph)
            self.assertEqual(self.call([],raw,self.policy|{"template_sha256":hashlib.sha256(raw).hexdigest()})["status"],"BLOCK")
    def test_huge_template(self):
        raw=b" "*65537
        self.assertEqual(self.call([],raw,self.policy|{"template_sha256":hashlib.sha256(raw).hexdigest()})["status"],"BLOCK")
