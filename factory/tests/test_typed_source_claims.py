import copy
import hashlib
import json
import unittest
from factory.quality.typed_source_claims import evaluate

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

class Claims(unittest.TestCase):
    def setUp(self):
        self.text="Fixture A — CAD 42.01; 2026-12-29; 2026-12-29T15:00:00Z; do not pay."
        self.record={"scope":"fixture","source_id":"doc-A","original_sha256":"a"*64,"page":1,
                     "text":self.text,"text_sha256":digest(self.text)}
        self.other={**self.record,"source_id":"doc-A-old","original_sha256":"b"*64,
                    "text":self.text.replace("42.01","42.10")}
        self.other["text_sha256"]=digest(self.other["text"])
        self.records=[self.record,self.other]
        self.claims=[self.claim("CAD 42.01","cad_cents",4201,"money"),
                     self.claim("2026-12-29","iso_date","2026-12-29","date"),
                     self.claim("2026-12-29T15:00:00Z","utc_instant","2026-12-29T15:00:00Z","date-time"),
                     self.claim("do not pay","verbatim","do not pay","quote")]

    def claim(self,quote,kind,value,ident,record=None):
        record=self.record if record is None else record
        start=record["text"].index(quote)
        return {"id":ident,"source_id":record["source_id"],"original_sha256":record["original_sha256"],
                "page":record["page"],"text_sha256":record["text_sha256"],"start":start,"end":start+len(quote),
                "quote":quote,"kind":kind,"value":value}

    def run_check(self,claims=None,records=None,scope="fixture",raw=None):
        if raw is None:
            raw=json.dumps({"version":1,"scope":scope,"claims":self.claims if claims is None else claims}).encode()
        r=evaluate("fixture",self.records if records is None else records,raw)
        self.assertFalse(r["release_authorized"])
        self.assertEqual(r["meaning"],"NOT CHECKED")
        return r["status"]

    def test_exact_literals_match_but_never_release(self):
        self.assertEqual(self.run_check(),"EXACT LITERALS MATCH")

    def test_similar_document_and_scope_confusion(self):
        for changes in ({"source_id":"doc-A-old"},{"original_sha256":"b"*64},{"page":True},
                        {"text_sha256":self.other["text_sha256"]}):
            claims=copy.deepcopy(self.claims);claims[0].update(changes)
            self.assertEqual(self.run_check(claims),"BLOCK")
        self.assertEqual(self.run_check(scope="other"),"BLOCK")

    def test_rounding_float_boolean_and_lost_negation(self):
        for value in (4201.0,True,4200,"4201"):
            c={**self.claims[0],"value":value}
            self.assertEqual(self.run_check([c]),"BLOCK")
        c={**self.claims[-1],"quote":"do pay","value":"do pay"}
        self.assertEqual(self.run_check([c]),"BLOCK")

    def test_dates_and_currency_strict(self):
        for text,kind,value in (("2026-02-29","iso_date","2026-02-29"),
                                ("12/29/2026","iso_date","2026-12-29"),
                                ("2026-12-29T01:30:00","utc_instant","2026-12-29T01:30:00Z"),
                                ("CAD 42.015","cad_cents",4202),
                                ("CAD -0.00","cad_cents",0),("CAD ४२.०१","cad_cents",4201)):
            rec={**self.record,"text":text,"text_sha256":digest(text)}
            self.assertEqual(self.run_check([self.claim(text,kind,value,"c",rec)],[rec]),"BLOCK")
        for text,kind,value in (("2028-02-29","iso_date","2028-02-29"),("CAD -42.01","cad_cents",-4201)):
            rec={**self.record,"text":text,"text_sha256":digest(text)}
            self.assertEqual(self.run_check([self.claim(text,kind,value,"c",rec)],[rec]),"EXACT LITERALS MATCH")

    def test_partial_number_or_timestamp_not_a_literal(self):
        for text,quote,kind,value in (
            ("CAD 42.015", "CAD 42.01", "cad_cents", 4201),
            ("XCAD 42.01","CAD 42.01","cad_cents",4201),
            ("2026-12-29T15:00:00Z","2026-12-29","iso_date","2026-12-29"),
            ("2026-12-29T15:00:00Zjunk","2026-12-29T15:00:00Z","utc_instant","2026-12-29T15:00:00Z")):
            rec={**self.record,"text":text,"text_sha256":digest(text)}
            self.assertEqual(self.run_check([self.claim(quote,kind,value,"c",rec)],[rec]),"BLOCK")

    def test_duplicate_keys_ids_and_extra_fields(self):
        self.assertEqual(self.run_check(raw=b'{"version":1,"version":1,"scope":"fixture","claims":[]}'),"BLOCK")
        self.assertEqual(self.run_check([self.claims[0],self.claims[0]]),"BLOCK")
        self.assertEqual(self.run_check([{**self.claims[0],"verified":True}]),"BLOCK")
        self.assertEqual(self.run_check([]),"BLOCK")

    def test_tampered_packet_and_ambiguous_versions(self):
        self.assertEqual(self.run_check(records=[{**self.record,"text":"edited"}]),"BLOCK")
        self.assertEqual(self.run_check(records=[self.record,self.record]),"BLOCK")
        self.assertEqual(self.run_check(records=[self.record,{**self.record,"page":2,"original_sha256":"c"*64}]),"BLOCK")

    def test_truncated_and_invalid_boundaries(self):
        for c in [{**self.claims[0],"start":True},{**self.claims[0],"end":999},
                  {**self.claims[0],"quote":"CAD 42.0"},{**self.claims[0],"start":-1}]:
            self.assertEqual(self.run_check([c]),"BLOCK")
        for raw in (b'{"claims":',b'{"value":NaN}',b'\xff',b"["*2000,b" "*(1024*1024+1)):
            self.assertEqual(self.run_check(raw=raw),"BLOCK")

if __name__=="__main__": unittest.main()
