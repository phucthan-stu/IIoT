"""Verify demo outcomes and prevent accidental live-system or credential access."""
import json
import socket
from unittest.mock import patch
import unittest

import security_policy_lab as policy
import security_project_checks as project
from security_demo import run


class SecurityDemoTests(unittest.TestCase):
    def test_five_model_cases_match_section_7(self):
        for number in range(1,6):
            with self.subTest(case=number):
                item=policy.run_case(number)
                self.assertEqual(item['status'],'PASS')
                self.assertEqual(item['scope'],'MODEL_OFFLINE')
        self.assertEqual(policy.positive_control()['temperature'],72.)

    def test_hmac_tag_rejects_in_range_tampering(self):
        model=policy.PolicyModel(True)
        body,mac=model.packet(temperature=95.)
        body['temperature']=25.
        self.assertEqual(model.request(model.tokens['sync'],body,mac),(400,'INTEGRITY_REJECTED'))
        self.assertEqual(model.temperature,69.5)

    def test_rate_limiter_does_not_block_other_identity_or_next_window(self):
        result=policy.experiment(5,True)
        self.assertEqual((result['accepted'],result['rejected']),(5,7))
        self.assertEqual((result['other_client'],result['next_window']),(200,200))

    def test_project_policy_uses_current_handlers_and_labels_the_hmac_gap(self):
        for number in range(1,6):
            with self.subTest(case=number):
                item=project.run_case(number)
                self.assertEqual(item['status'],'LIMITATION_CONFIRMED' if number==3 else 'PASS')
                self.assertEqual(item['scope'],'PROJECT_CODE_OFFLINE')
        self.assertEqual(project.run_case(3)['evidence']['altered_value_accepted'],25.)

    def test_default_demo_never_opens_network_or_real_operator_account(self):
        import sys
        from pathlib import Path
        sys.path.insert(0,str(Path(__file__).resolve().parent/'dashboard'))
        import operator_auth
        with patch.object(socket.socket,'connect',side_effect=AssertionError('Network access is forbidden')), \
             patch.object(operator_auth,'account_path',side_effect=AssertionError('Use a temporary account path')):
            report=run()
        self.assertFalse(report['production_security_complete'])
        self.assertEqual(len(report['cases']),10)

    def test_export_contains_no_ephemeral_keys_passwords_or_session_cookies(self):
        report=run('project',(1,))
        def visit(value):
            if isinstance(value,dict):
                self.assertFalse(set(value)&{'password','token','key','salt','hash','cookie'})
                for child in value.values():visit(child)
            elif isinstance(value,list):
                for child in value:visit(child)
        visit(report)
        json.dumps(report,allow_nan=False)

    def test_case_filter_does_not_run_unselected_scopes(self):
        with patch('security_project_checks.run_case',side_effect=AssertionError('Unexpected project check')):
            report=run('model',(4,))
        self.assertEqual([item['case'] for item in report['cases']],[4])

    def test_verification_is_not_an_optimized_away_assert(self):
        with self.assertRaises(RuntimeError):
            policy.require(False,'expected failure')


if __name__=='__main__':
    unittest.main()
