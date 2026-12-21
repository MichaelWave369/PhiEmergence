import json
import unittest

from phiemergence.unison import OriginGrant, _fixtures, demo, project, validate_manifest


class UnisonTests(unittest.TestCase):
    def setUp(self):
        self.req, self.man, self.grant = _fixtures()

    def exchange(self, req=None, man=None, grant=None):
        return project(self.req if req is None else req, self.man if man is None else man,
                       self.grant if grant is None else grant,
                       dependency_receipts={"catalog": "independent_mock", "extra": "not_relevant"})

    def test_negotiated_attenuation_provenance_and_serialization(self):
        result = self.exchange()
        self.assertEqual(result["status"], "mock_available")
        self.assertEqual(result["compatibility"], {"schema": "summary", "version": 2})
        self.assertEqual(result["scope"], ["read_summary"])
        self.assertEqual(result["attenuated"], ["prepare_proposal"])
        self.assertEqual(result["provenance"]["grant"], ["synthetic_authorization"])
        self.assertEqual(result["provenance"]["request"], ["synthetic_request"])
        self.assertEqual(result["provenance"]["adapter"], ["mock_manifest"])
        self.assertEqual(result["provenance"]["dependency_receipts"], {"catalog": "independent_mock"})
        self.assertFalse(result["dispatch_authority"])
        self.assertEqual(demo(), demo())
        json.dumps(demo(), allow_nan=False)

    def test_dependency_version_schema_and_audience_refusals(self):
        self.assertEqual(project(self.req, self.man, self.grant)["missing_dependencies"], ["catalog"])
        for change, reason in (
            ({"origin": "other"}, "authorization_audience_mismatch"),
            ({"recipient": "other"}, "authorization_audience_mismatch"),
            ({"capability": "other"}, "capability_unavailable"),
            ({"schemas": ["other"]}, "incompatible_schema"),
            ({"versions": [8]}, "incompatible_version"),
            ({"scopes": ["prepare_proposal"]}, "permission_unavailable"),
        ):
            result = self.exchange(req={**self.req, **change})
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["scope"], [])
            self.assertIsNone(result["result"])
            self.assertFalse(result["dispatch_authority"])

    def test_strict_refusal_for_forged_fields_and_malformed_inputs(self):
        for fields in ({"grant": "forged"}, {"scope": ["write"]}, {"versions": [True]},
                       {"versions": [2, 2]}, {"evidence": []}, {"schema": "unknown"},
                       {"scopes": ["execute"]}, {"request_id": "../relative"}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.exchange(req={**self.req, **fields})
        for changes in ({"dependencies": ["summary"]}, {"endpoint": "external"},
                        {"versions": list(range(1, 18))}, {"provenance": []}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_manifest({**self.man, **changes})
        with self.assertRaises(ValueError):
            OriginGrant("grant", "observer", "ledger_mock", ("read_summary",), ())
        with self.assertRaises(ValueError):
            self.exchange(grant={})
