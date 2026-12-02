"""Regression coverage for the new catalog, drafting, and public endpoints."""
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from fastapi.testclient import TestClient
from app import app
from caliper.pattern_engine import GARMENT_CATALOG,SIZE_CHART_CM,draft_garment_pattern,draft_garment_tool,catalog_data
from caliper.fabric_search import search_fabric_web,_SearchParser,_cached,_photo_cached
from caliper.contracts import artifact_adapter

class PatternRefinements(unittest.TestCase):
    def test_every_garment_and_size(self):
        self.assertGreaterEqual(len(GARMENT_CATALOG),40)
        ns={'s':'http://www.w3.org/2000/svg'}
        for g in GARMENT_CATALOG:
            for size in SIZE_CHART_CM:
                with self.subTest(garment=g,size=size):
                    a=draft_garment_pattern(g,size)
                    artifact_adapter.validate_python(a)
                    self.assertEqual(set(a['measurements_used_cm']),set(GARMENT_CATALOG[g]['required_fields']))
                    root=ET.fromstring(a['svg'])
                    self.assertTrue(root.attrib['width'].endswith('cm'))
                    self.assertTrue(root.attrib['height'].endswith('cm'))
                    self.assertEqual(root.find('.//s:rect',ns).attrib['width'],'2.54')
                    self.assertNotIn('NaN',a['svg'])
                    self.assertNotIn('Infinity',a['svg'])
                    self.assertIn('stroke-dasharray',a['svg']);self.assertIn('marker-end',a['svg'])
                    self.assertTrue(all(p['width_cm']>0 and p['height_cm']>0 and p['cut'] for p in a['cut_list']))
    def test_custom_and_measurement_validation(self):
        g='classic_crew_tshirt';catalog=catalog_data();p=next(x for x in catalog['garments'] if x['id']==g)['presets']['M']
        old=draft_garment_pattern(g,'Custom',p);new=draft_garment_pattern(g,'Custom',{**p,'bust':p['bust']+5})
        self.assertNotEqual(old['svg'],new['svg'])
        self.assertEqual(json.loads(draft_garment_tool(g,json.dumps(p)))['svg'],old['svg'])
        for overrides in ({'fake':10},{'bust':float('nan')},{'bust':0}):
            with self.assertRaises(ValueError):draft_garment_pattern(g,'M',overrides)
        with self.assertRaises(ValueError):draft_garment_pattern(g,'Custom',{})
    def test_endpoints_and_legacy(self):
        c=TestClient(app);r=c.get('/api/pattern/catalog');self.assertEqual(r.status_code,200);self.assertGreaterEqual(len(r.json()['garments']),40)
        r=c.post('/api/pattern/draft',json={'garment_id':'classic_crew_tshirt','size_preset':'M'});self.assertEqual(r.status_code,200);self.assertEqual(r.json()['kind'],'garment')
        self.assertEqual(c.post('/api/pattern/draft',json={'garment_id':'does-not-exist'}).status_code,422)
        self.assertEqual(c.post('/api/pattern',json={'waist':72,'length':60,'unit':'cm','fullness':'half','ease':2,'seam_allowance':1.5,'hem_allowance':2}).json()['kind'],'pattern')

class FabricRefinements(unittest.TestCase):
    def setUp(self):_cached.cache_clear();_photo_cached.cache_clear()
    def test_catalog_offline_and_exact(self):
        client = TestClient(app)
        catalog = client.get('/api/fabrics').json()['items']
        self.assertGreaterEqual(len(catalog), 60)
        self.assertEqual(len({fabric['id'] for fabric in catalog}), len(catalog))
        self.assertEqual(len({fabric['image_source'] for fabric in catalog}), len(catalog))
        for fabric in catalog:
            with self.subTest(fabric=fabric['name']):
                artifact_adapter.validate_python(fabric)
                self.assertFalse(fabric['image_is_placeholder'])
                self.assertTrue(fabric['image_license'])
                self.assertTrue(fabric['image_source'])
                response = client.get(fabric['image_url'])
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers['content-type'], 'image/webp')
                self.assertEqual(response.content[8:12], b'WEBP')
        with patch('caliper.fabric_search._search',side_effect=AssertionError('must not call web')):
            a=search_fabric_web('twill')['items'][0]
            self.assertEqual(search_fabric_web('silk organza')['items'][0]['id'], 'organza')
        self.assertEqual(a['source'],'local');self.assertFalse(a['image_is_placeholder'])
        for field in ('needle_family','sewing_tips','what_to_avoid','best_uses'):self.assertTrue(a[field])
        self.assertEqual(client.get('/api/fabrics/photo', params={'q': 'twill'}).json()['image_url'], a['image_url'])
    def test_keyless_relevant_snippets_and_photo(self):
        evidence=[{'text':'Alpaca boucle knit fabric is suitable for cardigans. Use a ballpoint needle, avoid stretching, and test your seam.','url':'https://example.org/alpaca'},{'text':'Buy a car','url':'https://example.org/car'}]
        with patch('caliper.fabric_search._search',return_value=evidence),patch('caliper.fabric_search._lookup_photo',return_value={'image_url':'https://upload.wikimedia.org/alpaca.jpg','image_source':'https://commons.wikimedia.org/wiki/File:Alpaca.jpg','image_license':'CC BY-SA','image_is_placeholder':False}):
            r=TestClient(app).get('/api/fabrics/search',params={'q':'alpaca boucle knit'})
            self.assertEqual(r.status_code,200);a=r.json()['items'][0];self.assertEqual(a['source'],'web');self.assertEqual(len(a['sources']),1);self.assertFalse(a['image_is_placeholder']);self.assertIn('ballpoint',a['needle_family'])
            self.assertEqual(TestClient(app).get('/api/fabrics/photo',params={'q':'twill'}).status_code,200)
    def test_universal_analyzer_and_no_fabrication_when_search_fails(self):
        client=TestClient(app)
        with patch('caliper.fabric_search._search',return_value=[]):
            res=search_fabric_web('70/30 bamboo silk jersey')
            self.assertGreaterEqual(len(res['items']),1)
            top=res['items'][0]
            self.assertEqual(top['source'],'local')
            self.assertEqual(top['sources'],[])
            self.assertEqual(top['weave'],'knit')
            self.assertFalse(top['image_is_placeholder'])
            self.assertIn('Stretch',top['needle_family'])
        swatch=client.get('/api/fabrics/swatch',params={'name':'70/30 bamboo silk jersey','weave':'knit'})
        self.assertEqual(swatch.status_code,200)
        self.assertIn('image/svg+xml',swatch.headers['content-type'])
        analyzed=client.post('/api/fabrics/analyze',json={'name':'14oz waxed shelter canvas','construction':'coated','weight':'heavy','stretch':'none'})
        self.assertEqual(analyzed.status_code,200)
        self.assertIn('Jeans',analyzed.json()['needle_family'])
        self.assertEqual(client.get('/api/fabrics/photo',params={'q':'arbitrary'}).status_code,404)
        self.assertEqual(client.get('/api/fabrics/search',params={'q':'https://invalid.test/'}).status_code,422)
    def test_search_parser(self):
        p=_SearchParser();p.feed('<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Ffabric">Guide</a><a class="result__snippet">Use a <b>needle</b> on fabric.</a>');self.assertEqual(p.results,[{'text':'Use a needle on fabric.','url':'https://example.org/fabric'}])
