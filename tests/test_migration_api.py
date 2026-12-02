import json
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app, run_calibration, CalibrateRequest
from caliper.agent import AgentResult
from caliper.studio import draft_pattern
from caliper.contracts import artifact_adapter

class MigrationAPITests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        self.payload={'provider':'deterministic','machine_id':'brother_sm3701'}

    def test_catalog_and_health(self):
        self.assertEqual(self.client.get('/api/machines').json()['count'],50)
        self.assertEqual(self.client.get('/api/health').json()['status'],'ok')
        self.assertEqual(self.client.get('/api/machine/not-a-machine').status_code,404)

    def test_logo_assets(self):
        svg=self.client.get('/assets/Logo/Caliper%20Logo.svg')
        self.assertEqual(svg.status_code,200)
        self.assertIn('image/svg+xml',svg.headers['content-type'])
        png=self.client.get('/assets/Logo/Caliper%20Logo.png')
        self.assertEqual(png.status_code,200)
        self.assertIn('image/png',png.headers['content-type'])
        self.assertEqual(self.client.get('/assets/caliper_logo.svg').status_code,404)
        self.assertEqual(self.client.get('/assets/caliper_logo.png').status_code,404)
        ea=self.client.get('/assets/EA-01_Miniature_Embroidered_Fashion_Figures.png')
        self.assertEqual(ea.status_code,200)
        self.assertIn('image/png',ea.headers['content-type'])
        dial=self.client.get('/assets/HA-11_Faceplate.png')
        self.assertEqual(dial.status_code,200)
        self.assertIn('image/png',dial.headers['content-type'])

    def test_stream_only_public_tool_activity(self):
        payload={**self.payload,'message':'I am sewing polyester spandex jersey knit, 200 GSM with 50% stretch, for a side seam. Recommend a starting setup.'}
        with self.client.stream('POST','/api/agent/stream',json=payload) as response:
            self.assertEqual(response.status_code,200)
            events=[json.loads(line) for line in response.iter_lines() if line]
        self.assertEqual(events[0]['type'],'status')
        self.assertEqual(events[-1]['type'],'result')
        self.assertTrue(any(e['type']=='tool' for e in events))
        final=events[-1]['data']
        self.assertEqual(final['provider'],'deterministic')
        self.assertEqual(final['dials']['tension'],3.5)
        self.assertTrue(all(set(e)=={'step','tool_name','status'} for e in final['trace']))
        self.assertNotIn('thought',json.dumps(events))
        self.assertLessEqual(len(final['trace']),6)

    def test_invalid_secret_not_echoed(self):
        marker='secret-marker-'*50
        response=self.client.post('/api/calibrate',json={**self.payload,'message':'sewing cotton','api_key':marker})
        self.assertEqual(response.status_code,422)
        self.assertNotIn(marker,response.text)

    def test_no_generated_text_proposal_even_if_formatted(self):
        fake='CALIBRATION RECOMMENDATIONS\n- Upper Tension Dial: 9.0\n- Stitch Length: 1.0 mm\n- Stitch Width: 0.0 mm'
        with patch('app.run_agent',return_value=AgentResult(final_answer=fake,provider='gemini',trace=[{'tool_name':'calculate_fabric_calibration','observation':fake}])):
            result=run_calibration(CalibrateRequest(message='sewing cotton',provider='gemini'))
        self.assertIsNone(result['dials'])

    def test_artifact_geometry_and_strict_inputs(self):
        pattern=json.loads(draft_pattern(28,22,'half',1,.5,.5,'in'))
        artifact_adapter.validate_python(pattern)
        pattern['cut_inner']=.1
        with self.assertRaises(ValueError): artifact_adapter.validate_python(pattern)
        self.assertEqual(self.client.post('/api/yardage',json={'pattern_width':30,'pattern_height':50,'fabric_width':100,'pieces':2.5,'unit':'cm'}).status_code,422)
        result=self.client.post('/api/yardage',json={'pattern_width':30,'pattern_height':50,'fabric_width':100,'pieces':4,'unit':'cm'}).json()
        self.assertEqual(result['meters'],1)

    def test_provider_fallback_and_no_secret_in_output(self):
        with patch('app.run_agent',return_value=AgentResult(final_answer='test-key-123',provider='deterministic',stopped_reason='fallback_executed (Gemini unavailable)')):
            result=run_calibration(CalibrateRequest(message='sewing cotton',provider='gemini',api_key='test-key-123'))
        self.assertEqual(result['provider'],'deterministic')
        self.assertTrue(result['stopped_reason'].startswith('fallback_executed'))
        self.assertNotIn('test-key-123',json.dumps(result))
