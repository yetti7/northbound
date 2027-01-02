import copy
import json
import os
import unittest
from unittest.mock import patch
import ci_common as common


class CompatibilityTests(unittest.TestCase):
    def test_provenance_is_separate_from_compatibility(self):
        expected={'tree':'a'*40,'runtime':{'native_libraries':{'libc.so.6':['abc']}},'sqlite':'3.46'}
        for image in ['20261214.36.1','20261220.41.1']:
            with patch.dict(os.environ,{'ImageVersion':image}):
                self.assertEqual(common.runner_provenance()['ImageVersion'],image)
                common.assert_compatible(expected,expected,common.digest(expected))

    def test_native_runtime_drift_is_rejected_with_field_diagnostics(self):
        expected={'runtime':{'native_libraries':{'libc.so.6':['abc']}},'python':'3.13.18'}
        observed=copy.deepcopy(expected);observed['runtime']['native_libraries']['libc.so.6']=['changed']
        with patch('builtins.print') as output,self.assertRaises(RuntimeError):
            common.assert_compatible(observed,expected,common.digest(expected))
        self.assertIn('runtime.native_libraries.libc.so.6',str(output.call_args_list))

    def test_missing_fields_and_unbound_expected_fingerprint_fail_closed(self):
        for observed in [{},{'tree':'wrong'}]:
            with self.assertRaises(RuntimeError):common.assert_compatible(observed,{'tree':'right'},common.digest({'tree':'right'}))
        with self.assertRaises(RuntimeError):common.assert_compatible({'tree':'right'},{'tree':'right'},'forged')

    def test_environment_transport_does_not_accept_a_different_key(self):
        expected={'tree':'right'}
        with patch.dict(os.environ,{'CI_EXPECTED_FINGERPRINT':json.dumps(expected),'CI_VALIDATION_KEY':'wrong'}):
            with self.assertRaises(RuntimeError):common.assert_compatible(expected)

    def test_actual_fingerprint_ignores_only_runner_revision(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'requirements.lock').write_text('Django==5.2.17\n')
            with patch.object(common,'ROOT',root), patch.object(common,'inputs',return_value={'python':'3.13.18'}), \
                 patch.object(common,'git',side_effect=lambda *args:'' if args[0]=='status' else 'a'*40), \
                 patch.object(common,'policy_digest',return_value='policy'), \
                 patch.object(common,'measured_runtime',return_value={'native':'same'}) as measured, \
                 patch('platform.python_version',return_value='3.13.18'), patch('sys.platform','linux'), \
                 patch('importlib.metadata.version',return_value='5.2.17'):
                fingerprints=[]
                for image in ['old-image','new-image']:
                    with patch.dict(os.environ,{'ImageVersion':image}):fingerprints.append(common.fingerprint({'tests':['test']}))
                self.assertEqual(fingerprints[0],fingerprints[1])
                measured.return_value={'native':'changed'}
                with patch.dict(os.environ,{'ImageVersion':'new-image'}):changed=common.fingerprint({'tests':['test']})
                self.assertNotEqual(common.digest(changed),common.digest(fingerprints[0]))

    def test_native_measurement_hashes_payload_and_fails_without_maps(self):
        import tempfile
        from pathlib import Path
        real_path=Path
        with tempfile.TemporaryDirectory() as directory:
            library=Path(directory)/'libfixture.so';library.write_bytes(b'payload one')
            maps=Path(directory)/'maps';maps.write_text('0-1 r-xp 0 00:00 1 '+str(library)+'\n')
            with patch.object(common,'Path',side_effect=lambda path:maps if str(path)=='/proc/self/maps' else real_path(path)):
                first=common._measured_runtime()
                library.write_bytes(b'payload two');second=common._measured_runtime()
                self.assertNotEqual(first['native_libraries'],second['native_libraries'])
                maps.unlink()
                with self.assertRaises(RuntimeError):common._measured_runtime()
