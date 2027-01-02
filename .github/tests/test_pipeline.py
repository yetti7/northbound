"""Focused release-control tests: synthetic API/registry data, never live writes."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.github/scripts'))
import ci_common as common
import ci_inventory as inventory
import ci_receipts as receipts
import ci_pipeline as pipeline
import yaml

SHA = 'a' * 40
IMAGE_DIGEST = 'sha256:' + 'b' * 64


def run(**changes):
    value = {'id': 12, 'run_attempt': 1, 'repository': {'full_name': common.REPOSITORY},
             'path': common.WORKFLOW, 'head_sha': SHA, 'head_branch': 'main',
             'event': 'push', 'status': 'completed', 'conclusion': 'success'}
    value.update(changes)
    return value


class InventoryTests(unittest.TestCase):
    def test_every_test_exactly_once_and_classes_stay_together(self):
        ids = [f'core.example.C{i}.test_{j}' for i in range(20) for j in range(i + 1)]
        bins = inventory.assign(ids)
        self.assertEqual(sorted(t for group in bins for t in group), sorted(ids))
        self.assertEqual(inventory.assign(list(reversed(ids))), bins)
        for name in {t.rsplit('.', 1)[0] for t in ids}:
            self.assertEqual(sum(any(t.rsplit('.', 1)[0] == name for t in group) for group in bins), 1)

    def test_duplicates_or_empty_inventory_fail_closed(self):
        for ids in ([], ['C.test'] * 2):
            with self.assertRaises(RuntimeError):inventory.assign(ids)

    def test_inherited_ids_are_distinct_and_preserved(self):
        ids = [f'C{i}.test_inherited' for i in range(4)]
        self.assertEqual(sum(map(len, inventory.assign(ids))), 4)

    def test_reconcile_rejects_missing_duplicate_and_incomplete_reports(self):
        ids = [f'C{i}.test_a' for i in range(4)]
        manifest = {'tests': ids, 'shards': inventory.assign(ids)}
        reports = [{'shard': i, 'success': True, 'inventory': common.digest(manifest),
                    'planned': group, 'executed': group, 'skipped': []} for i, group in enumerate(manifest['shards'])]
        receipts.reconcile(manifest, reports)
        for bad in (reports[:3], [reports[0]] * 4):
            with self.assertRaises(RuntimeError):receipts.reconcile(manifest, bad)
        bad = copy.deepcopy(reports);bad[0]['executed'] = []
        with self.assertRaises(RuntimeError):receipts.reconcile(manifest, bad)
        bad = copy.deepcopy(reports);bad[0]['success'] = False
        with self.assertRaises(RuntimeError):receipts.reconcile(manifest, bad)


class ReceiptTests(unittest.TestCase):
    def test_only_exact_successful_attempt_and_trusted_workflow_is_accepted(self):
        receipts.successful_run(run(), 12, 1)
        for changes in ({'run_attempt':2}, {'conclusion':'failure'}, {'conclusion':'cancelled'},
                        {'status':'in_progress'}, {'path':'.github/workflows/untrusted.yml'},
                        {'repository':{'full_name':'attacker/fork'}}):
            with self.subTest(changes=changes), self.assertRaises(RuntimeError):
                receipts.successful_run(run(**changes), 12, 1)

    def test_incomplete_current_run_exception_is_only_for_exact_main_builder(self):
        pending = run(status='in_progress', conclusion=None)
        environment = {'GITHUB_RUN_ID':'12','GITHUB_EVENT_NAME':'push','GITHUB_REF':'refs/heads/main','GITHUB_SHA':SHA}
        with patch.dict(os.environ, environment):
            receipts.successful_run(pending, 12, 1, allow_current=True)
            with self.assertRaises(RuntimeError):receipts.successful_run(pending, 12, 1)
        with patch.dict(os.environ, {**environment,'GITHUB_REF':'refs/pull/2/merge'}):
            with self.assertRaises(RuntimeError):receipts.successful_run(pending, 12, 1, allow_current=True)

    def test_every_gate_is_required_and_cannot_be_skipped_or_duplicated(self):
        jobs = [{'name':n,'conclusion':'success'} for n in receipts.REQUIRED]
        receipts.successful_jobs(jobs)
        for bad in (jobs[:-1],jobs+[jobs[0]], [{**j,'conclusion':'skipped'} for j in jobs]):
            with self.assertRaises(RuntimeError):receipts.successful_jobs(bad)

    def test_failed_or_missing_reuse_is_a_fresh_validation_decision(self):
        with patch.object(receipts, 'api', side_effect=OSError('unavailable')):
            self.assertIsNone(receipts.find_reuse('key', SHA))

    def test_artifact_metadata_cannot_override_key_or_inventory(self):
        for value in ({'schema':1,'key':'forged'}, {'schema':1,'key':'key','fingerprint':{}}):
            with self.assertRaises(RuntimeError):receipts.verify_origin(value,'key')

    def test_base_policy_changes_are_not_eligible_for_reuse(self):
        with patch.object(receipts, 'policy_files', return_value=['.github/control.py']), \
                patch.object(receipts, 'api', side_effect=[{'tree':{'sha':'tree'}}, {'tree':[{'path':'.github/control.py','type':'blob','mode':'100644'}]}, {'type':'file','encoding':'base64','content':'Y2hhbmdlZA=='}]):
            with self.assertRaises(RuntimeError):receipts.trusted_policy_at(SHA,'old-policy')


class CandidateTests(unittest.TestCase):
    def registry(self, arches=('amd64','arm64'), version='v1.1.8', sha=SHA):
        registry = Mock()
        index = {'manifests':[{'platform':{'os':'linux','architecture':a},'digest':a} for a in arches]}
        runtime = {'config':{'Env':['NORTHBOUND_VERSION='+version], 'Labels':{
            'org.opencontainers.image.revision':sha,'org.opencontainers.image.version':version}}}
        def fetch(kind, reference, **kwargs):
            if reference in ('ci-'+SHA,'v1.1.8'):return index, IMAGE_DIGEST
            if kind == 'manifests':return {'config':{'digest':'config'}},IMAGE_DIGEST
            return runtime, IMAGE_DIGEST
        registry.fetch.side_effect = fetch
        return registry

    def test_both_architectures_revision_and_runtime_version_are_verified(self):
        self.assertEqual(pipeline.check_image(self.registry(),'v1.1.8',SHA,'v1.1.8'),IMAGE_DIGEST)
        for registry in (self.registry(('amd64',)),self.registry(('amd64','amd64')),self.registry(version='v1.1.7'),self.registry(sha='c'*40)):
            with self.assertRaises(RuntimeError):pipeline.check_image(registry,'v1.1.8',SHA,'v1.1.8')

    def test_immutable_version_collision_never_writes(self):
        registry = Mock()
        with patch.object(pipeline,'tag_commit',return_value=SHA), \
                patch.object(pipeline,'verified_candidate',return_value={'digest':IMAGE_DIGEST}), \
                patch.object(pipeline,'check_image',return_value='sha256:'+'c'*64), \
                patch.object(pipeline.subprocess,'run') as execute:
            with self.assertRaises(RuntimeError):pipeline.bind(registry,'v1.1.8')
            execute.assert_not_called()

    def test_matching_version_binding_is_idempotent(self):
        with patch.object(pipeline,'tag_commit',return_value=SHA), \
                patch.object(pipeline,'verified_candidate',return_value={'digest':IMAGE_DIGEST}), \
                patch.object(pipeline,'check_image',return_value=IMAGE_DIGEST), \
                patch.object(pipeline.subprocess,'run') as execute:
            pipeline.bind(Mock(),'v1.1.8');execute.assert_not_called()

    def test_lightweight_tags_are_rejected(self):
        with patch.object(pipeline,'api',return_value={'object':{'type':'commit','sha':SHA}}):
            with self.assertRaises(RuntimeError):pipeline.tag_commit('v1.1.8')

    def test_version_order_preserves_letter_hotfixes_and_forbids_malformed_versions(self):
        versions = ['v1.1.7','v1.1.7a','v1.1.7b','v1.1.7z','v1.1.7aa','v1.1.8']
        self.assertEqual(sorted(versions,key=pipeline.version_order),versions)
        for version in ('v01.1.8','v1.1.8-rc.1','stable','v1.1.8\n'):
            with self.assertRaises(RuntimeError):pipeline.version_order(version)

    def test_attestation_verification_pins_workflow_source_ref_commit_and_subject(self):
        statement = {'predicateType':common.PREDICATE,'subject':[{'digest':{'sha256':IMAGE_DIGEST[7:]}}],
                     'predicate':{'sha':SHA,'digest':IMAGE_DIGEST,'build':{'run_id':12,'attempt':1}}}
        completed = Mock(stdout=json.dumps([{'verificationResult':{'statement':statement}}]))
        with patch.object(pipeline.subprocess,'run',return_value=completed) as execute:
            pipeline.verified_statement(IMAGE_DIGEST,SHA)
            args=execute.call_args.args[0]
            self.assertIn('--signer-workflow',args);self.assertIn('--source-digest',args)
            self.assertIn('--source-ref',args);self.assertIn('refs/heads/main',args)
        statement['subject'][0]['digest']['sha256']='c'*64
        completed.stdout=json.dumps([{'verificationResult':{'statement':statement}}])
        with patch.object(pipeline.subprocess,'run',return_value=completed):
            with self.assertRaises(RuntimeError):pipeline.verified_statement(IMAGE_DIGEST,SHA)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.workflow=yaml.safe_load((ROOT/'.github/workflows/container.yml').read_text())

    def test_single_publication_trigger_and_read_only_default(self):
        self.assertEqual(self.workflow['on']['release']['types'],['published'])
        self.assertEqual(self.workflow['permissions'],{'contents':'read'})
        self.assertNotIn('pull_request_target',self.workflow['on'])
        self.assertNotIn('workflow_run',self.workflow['on'])

    def test_four_isolated_shards_and_no_regression_jobs_on_release_or_tags(self):
        jobs=self.workflow['jobs']
        self.assertEqual(jobs['django']['strategy']['matrix']['shard'],[0,1,2,3])
        self.assertEqual(set(jobs['validation']['needs']),{'preflight','django','postgres','sqlite-file'})
        self.assertIn("github.ref == 'refs/heads/main'",jobs['preflight']['if'])
        for job in ('bind-version','promote','manual-channels'):
            self.assertNotIn('needs',jobs[job])
            self.assertNotIn('manage.py test',json.dumps(jobs[job]))
            self.assertNotIn('build-push-action',json.dumps(jobs[job]))

    def test_only_trusted_jobs_can_publish_and_all_actions_are_commit_pinned(self):
        for name,job in self.workflow['jobs'].items():
            if job.get('permissions',{}).get('packages')=='write':
                self.assertIn(name,('build','bind-version','promote','manual-channels'))
                self.assertNotIn("github.event_name == 'pull_request'",job['if'])
            for step in job.get('steps',[]):
                if 'uses' in step:self.assertRegex(step['uses'],r'^[\w/-]+@[0-9a-f]{40}$')
                if 'actions/checkout@' in step.get('uses',''):
                    self.assertIs(step['with']['persist-credentials'],False)
        self.assertEqual(self.workflow['jobs']['promote']['permissions']['contents'],'read')
        self.assertEqual(self.workflow['jobs']['manual-channels']['permissions']['contents'],'write')

    def test_only_one_multi_architecture_build_definition(self):
        builds=[step for job in self.workflow['jobs'].values() for step in job.get('steps',[]) if 'docker/build-push-action@' in step.get('uses','')]
        self.assertEqual(len(builds),1)
        self.assertEqual(builds[0]['with']['platforms'],'linux/amd64,linux/arm64')
        self.assertEqual(builds[0]['with']['context'],'https://github.com/yetti7/northbound.git#${{ github.sha }}')
        self.assertEqual(builds[0]['with']['github-token'],'')
        self.assertIn('steps.prepare.outputs.version',builds[0]['with']['build-args'])

    def test_rollback_and_promotion_share_registry_serialization(self):
        jobs=self.workflow['jobs']
        self.assertEqual(jobs['promote']['concurrency'],jobs['manual-channels']['concurrency'])
        self.assertFalse(jobs['promote']['concurrency']['cancel-in-progress'])


class ProductionHashingContractTests(unittest.TestCase):
    def test_ci_hashing_is_not_production_hashing_and_defaults_still_work(self):
        from django.conf import global_settings, settings
        from django.contrib.auth.hashers import check_password, identify_hasher, make_password
        from django.test import override_settings
        import reading_challenge.settings as production
        configured = getattr(production,'PASSWORD_HASHERS',global_settings.PASSWORD_HASHERS)
        self.assertFalse(any('MD5' in name for name in configured))
        self.assertEqual(settings.PASSWORD_HASHERS[0], 'django.contrib.auth.hashers.MD5PasswordHasher')
        self.assertTrue(set(configured) <= set(settings.PASSWORD_HASHERS))
        with override_settings(PASSWORD_HASHERS=configured):
            encoded=make_password('synthetic-contract-password')
            self.assertEqual(identify_hasher(encoded).algorithm,'pbkdf2_sha256')
            self.assertTrue(check_password('synthetic-contract-password',encoded))
            self.assertFalse(check_password('wrong-password',encoded))
        self.assertIn('.github',(ROOT/'.dockerignore').read_text().splitlines())


class OriginVerificationTests(unittest.TestCase):
    def setUp(self):
        manifest={'tests':['C.test'],'shards':[['C.test'],[],[],[]]}
        fp={'tree':'tree','policy':'policy','inventory':common.digest(manifest)}
        self.receipt={'schema':1,'key':common.digest(fp),'fingerprint':fp,'inventory':manifest,
                      'origin':{'run_id':12,'attempt':1,'sha':SHA,'base_sha':'d'*40}}
        self.root=run(head_repository={'full_name':common.REPOSITORY})
        self.latest=[self.root]
        self.jobs=[{'name':n,'conclusion':'success'} for n in receipts.REQUIRED]
        self.tree='tree'

    def api(self,path):
        if path=='/actions/runs/12':return self.root
        if path.startswith('/actions/workflows/'):return {'workflow_runs':self.latest}
        if path.startswith('/git/commits/'):return {'tree':{'sha':self.tree}}
        raise AssertionError(path)

    def verify(self):
        with patch.object(receipts,'api',side_effect=self.api), patch.object(receipts,'pages',return_value=self.jobs):
            return receipts.verify_origin(self.receipt,self.receipt['key'])

    def test_valid_exact_main_evidence_is_accepted(self):
        self.verify()

    def test_tag_push_does_not_supersede_main_validation(self):
        self.latest.append(run(id=13,head_branch='v1.1.8'))
        self.verify()

    def test_new_failed_main_run_invalidates_older_green_evidence(self):
        self.latest.append(run(id=13,conclusion='failure'))
        with self.assertRaises(RuntimeError):self.verify()

    def test_fork_source_and_different_tree_are_rejected(self):
        self.root['head_repository']['full_name']='attacker/fork'
        with self.assertRaises(RuntimeError):self.verify()
        self.root['head_repository']['full_name']=common.REPOSITORY;self.tree='wrong'
        with self.assertRaises(RuntimeError):self.verify()

    def test_pr_evidence_requires_official_base_and_trusted_policy(self):
        self.root.update(event='pull_request',head_branch='feature',pull_requests=[{'base':{'sha':'d'*40}}])
        with patch.object(receipts,'trusted_policy_at') as policy:
            self.verify();policy.assert_called_once_with('d'*40,'policy')
        self.receipt['origin']['base_sha']='e'*40
        with self.assertRaises(RuntimeError):self.verify()

    def test_non_successful_required_job_invalidates_evidence(self):
        self.jobs[0]['conclusion']='cancelled'
        with self.assertRaises(RuntimeError):self.verify()


class PromotionSafetyTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.release={'id':18,'tag_name':'v1.1.8','draft':False,'prerelease':False,'published_at':'2026-12-29T00:00:00Z'}
        self.latest=self.release
        self.state={name:{'digest':'sha256:'+'c'*64,'version':'v1.1.7'} for name in ('latest','stable')}
        self.record={'digest':IMAGE_DIGEST}
        self.environment={'GITHUB_EVENT_NAME':'release','GITHUB_REF':'refs/tags/v1.1.8',
                          'GITHUB_SHA':SHA,'GITHUB_ACTOR':'yetti7',
                          'CI_OPERATION_RECORD':str(Path(self.directory.name)/'operation.json')}
        self.calls=[]

    def api(self,path,**kwargs):
        self.calls.append((path,kwargs))
        if path=='/releases/tags/v1.1.8':return self.release
        if path=='/releases/latest':return self.latest
        if path=='/releases/18' and kwargs.get('method')=='PATCH':
            self.assertTrue(Path(os.environ['CI_OPERATION_RECORD']).exists())
            self.latest=self.release;return self.release
        raise AssertionError(path)

    def execute(self,operation='published',**overrides):
        with patch.dict(os.environ,{**self.environment,**overrides}), \
                patch.object(pipeline,'event',return_value={'action':'published','release':self.release}), \
                patch.object(pipeline,'api',side_effect=self.api), \
                patch.object(pipeline,'tag_commit',return_value=SHA), \
                patch.object(pipeline,'verified_candidate',return_value=self.record), \
                patch.object(pipeline,'floating_state',return_value=self.state), \
                patch.object(pipeline.channels,'newest_stable',return_value=self.release), \
                patch.object(pipeline,'check_image',return_value=IMAGE_DIGEST), \
                patch.object(pipeline.subprocess,'run') as write_image:
            pipeline.promote(Mock(),'v1.1.8',operation)
            return write_image

    def manual(self,operation='recover',**changes):
        return self.execute(operation,GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_REF='refs/heads/main',
                            CI_CONFIRMATION=operation.upper()+' v1.1.8',CI_REASON='approved recovery',
                            CI_EXPECTED_LATEST=self.state['latest']['digest'],
                            CI_EXPECTED_STABLE=self.state['stable']['digest'],**changes)

    def test_approved_publication_promotes_only_verified_digest(self):
        writer=self.execute()
        self.assertIn('ghcr.io/yetti7/northbound@'+IMAGE_DIGEST,writer.call_args.args[0])
        self.assertEqual(writer.call_count,1)

    def test_already_promoted_release_is_idempotent(self):
        for value in self.state.values():value['digest']=IMAGE_DIGEST
        self.execute().assert_not_called()

    def test_superseded_release_and_automatic_downgrade_never_write(self):
        self.latest={**self.release,'id':19}
        with self.assertRaises(RuntimeError):self.execute()
        self.latest=self.release;self.state['stable']['version']='v1.1.9'
        with self.assertRaises(RuntimeError):self.execute()

    def test_rollback_requires_authorized_operator_confirmation_and_expected_state(self):
        with self.assertRaises(RuntimeError):self.manual('rollback',GITHUB_ACTOR='outsider')
        with self.assertRaises(RuntimeError):self.execute('rollback',GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_REF='refs/heads/main')
        self.state['latest']['digest']='changed'
        with self.assertRaises(RuntimeError):self.execute('rollback',GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_REF='refs/heads/main',
            CI_CONFIRMATION='ROLLBACK v1.1.8',CI_REASON='reason',CI_EXPECTED_LATEST=IMAGE_DIGEST,CI_EXPECTED_STABLE=IMAGE_DIGEST)

    def test_rollback_sets_authority_before_registry_writes(self):
        self.latest={**self.release,'id':19};self.state['stable']['version']='v1.1.9'
        self.manual('rollback')
        self.assertTrue(any(path=='/releases/18' and args.get('method')=='PATCH' for path,args in self.calls))

    def test_explicit_recovery_can_finish_partial_rollback_but_cannot_choose_nonlatest_release(self):
        self.state['latest']['version']='v1.1.9'
        self.manual('recover')
        self.latest={**self.release,'id':19}
        with self.assertRaises(RuntimeError):self.manual('recover')

    def test_partial_promotion_verification_is_not_reported_as_success(self):
        with patch.object(pipeline,'check_image',return_value='wrong'):
            # execute() normally supplies a known-good verifier; exercise the
            # real guard with a record mismatch instead of hiding the failure.
            self.record={'digest':'sha256:'+'d'*64}
            with self.assertRaises(RuntimeError):self.execute()

    def test_unknown_operation_is_rejected(self):
        with self.assertRaises(RuntimeError):self.execute('unrecognized')

    def test_release_tag_movement_is_rejected(self):
        with self.assertRaises(RuntimeError):self.execute(GITHUB_SHA='f'*40)


class RunnerIntegrationTests(unittest.TestCase):
    def synthetic(self):
        return [type('Fixture'+str(i),(unittest.TestCase,),{'test_case':lambda self:None})('test_case') for i in range(4)]

    def test_real_runner_accepts_tuple_labels_and_executes_only_one_complete_shard(self):
        tests=self.synthetic();ids=sorted(t.id() for t in tests)
        manifest={'tests':ids,'shards':inventory.assign(ids),'intentional_repetitions':{'sqlite-file':ids}}
        with tempfile.TemporaryDirectory() as directory:
            environment={'CI_SHARD':'0','CI_INVENTORY_DIGEST':common.digest(manifest),
                         'CI_VALIDATION_KEY':common.digest({'fixture':1}),'CI_EXPECTED_FINGERPRINT':json.dumps({'fixture':1}),
                         'CI_SHARD_REPORT':str(Path(directory)/'report.json')}
            with patch.dict(os.environ,environment), patch.object(inventory,'collect',return_value=tests), \
                    patch.object(inventory,'inventory',return_value=manifest), \
                    patch.object(inventory,'fingerprint',return_value={'fixture':1}):
                runner=inventory.runner_class()(verbosity=0)
                suite=runner.build_suite(('core','reading_challenge'))
                import io
                result=unittest.TextTestRunner(stream=io.StringIO(),resultclass=inventory.RecordingResult).run(suite)
                self.assertEqual(runner.suite_result(suite,result),0)
                report=json.loads(Path(environment['CI_SHARD_REPORT']).read_text())
                self.assertEqual(report['planned'],manifest['shards'][0])
                self.assertEqual(report['executed'],report['planned'])
                self.assertEqual(set(report['seconds']),set(report['executed']))

    def test_file_repetition_executes_exactly_the_documented_ids(self):
        tests=self.synthetic();ids=sorted(t.id() for t in tests)
        manifest={'tests':ids,'shards':inventory.assign(ids),'intentional_repetitions':{'sqlite-file':ids[:2]}}
        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(os.environ,{'CI_INVENTORY_DIGEST':common.digest(manifest),
                    'CI_VALIDATION_KEY':common.digest({'fixture':1}),'CI_EXPECTED_FINGERPRINT':json.dumps({'fixture':1}),
                    'CI_SHARD_REPORT':str(Path(directory)/'file.json')}), \
                patch.object(inventory,'collect',return_value=tests), \
                patch.object(inventory,'inventory',return_value=manifest), \
                patch.object(inventory,'fingerprint',return_value={'fixture':1}):
            runner=inventory.runner_class(file_mode=True)(verbosity=0)
            suite=runner.build_suite(('core.test_checkpoint_contention','core.test_checkpoint_acknowledgements'))
            self.assertEqual(sorted(t.id() for t in suite),ids[:2])


class FingerprintTests(unittest.TestCase):
    def versions(self):
        result={}
        for line in (ROOT/'requirements.lock').read_text().splitlines():
            if line and not line.startswith(('#',' ')):
                name,version=line.rstrip(' \\').split('==');result[name]=version
        return result

    def test_runner_image_is_provenance_and_dependency_drift_is_rejected(self):
        versions=self.versions()
        with patch('platform.python_version',return_value=common.inputs()['python']), \
                patch('platform.machine',return_value='x86_64'), patch('sys.platform','linux'), \
                patch('importlib.metadata.version',side_effect=lambda name:versions[name]), \
                patch.object(common,'git',side_effect=lambda *args:'tree' if args[0]=='rev-parse' else ''), \
                patch.object(common,'measured_runtime',return_value={'native':'same'}):
            with patch.dict(os.environ,{'ImageVersion':'runner-A'}):first=common.fingerprint({'tests':[]})
            with patch.dict(os.environ,{'ImageVersion':'runner-B'}):second=common.fingerprint({'tests':[]})
            self.assertEqual(common.digest(first),common.digest(second))
            versions['Django']='wrong'
            with patch.dict(os.environ,{'ImageVersion':'runner-A'}), self.assertRaises(RuntimeError):
                common.fingerprint({'tests':[]})

    def test_missing_environment_identity_is_not_reusable(self):
        with patch('platform.python_version',return_value='wrong'), self.assertRaises(RuntimeError):
            common.fingerprint({'tests':[]})


class SmokeIsolationTests(unittest.TestCase):
    def test_smoke_uses_exact_digest_no_network_no_host_volumes_and_cleans_up(self):
        import ci_smoke
        with patch.object(ci_smoke.subprocess,'run',return_value=Mock(returncode=0)) as execute:
            ci_smoke.check(IMAGE_DIGEST)
            commands=[call.args[0] for call in execute.call_args_list]
            launch=commands[0]
            self.assertIn('--read-only',launch);self.assertIn('none',launch)
            self.assertNotIn('-v',launch);self.assertNotIn('--volume',launch)
            self.assertEqual(launch[-1],'ghcr.io/yetti7/northbound@'+IMAGE_DIGEST)
            self.assertEqual(commands[-1][:3],['docker','rm','-f'])

    def test_smoke_failure_still_cleans_up(self):
        import ci_smoke
        with patch.object(ci_smoke.subprocess,'run',side_effect=[RuntimeError('failure'),Mock(returncode=0)]) as execute:
            with self.assertRaises(RuntimeError):ci_smoke.check(IMAGE_DIGEST)
            self.assertEqual(execute.call_args.args[0][:3],['docker','rm','-f'])


class VerifiedCandidateGateTests(unittest.TestCase):
    def setUp(self):
        self.build=run(id=22)
        self.origin=run(id=12,head_sha='d'*40,head_branch='feature',event='pull_request')
        fp={'tree':'tree'}
        self.record={'schema':1,'version':'v1.1.8','sha':SHA,'tree':'tree','digest':IMAGE_DIGEST,
                     'build':{'run_id':22,'attempt':1},'validation':{'key':common.digest(fp),
                         'fingerprint':fp,'origin':{'run_id':12,'attempt':1,'sha':'d'*40}}}
        self.builds=[self.build]

    def api(self,path):
        if path.startswith('/git/commits/'):return {'tree':{'sha':'tree'}}
        if path=='/actions/runs/22':return self.build
        if path=='/actions/runs/12':return self.origin
        if 'event=push' in path:return {'workflow_runs':self.builds}
        if 'event=pull_request' in path:return {'workflow_runs':[self.origin]}
        raise AssertionError(path)

    def pages(self,path,key):
        if '/runs/22/' in path:return [{'name':'Build candidate','conclusion':'success'}]
        return [{'name':n,'conclusion':'success'} for n in receipts.REQUIRED]

    def verify(self):
        with patch.object(pipeline,'check_image',return_value=IMAGE_DIGEST), \
                patch.object(pipeline,'verified_statement',return_value=self.record), \
                patch.object(pipeline,'api',side_effect=self.api),patch.object(pipeline,'pages',side_effect=self.pages):
            return pipeline.verified_candidate(Mock(),'v1.1.8',SHA,'v1.1.8')

    def test_trusted_complete_candidate_and_tag_run_are_accepted(self):
        self.builds.append(run(id=23,head_branch='v1.1.8'))
        self.verify()

    def test_new_failed_build_or_superseded_origin_is_rejected(self):
        self.builds.append(run(id=23,conclusion='failure'))
        with self.assertRaises(RuntimeError):self.verify()
        self.builds=[self.build];self.origin['run_attempt']=2
        with self.assertRaises(RuntimeError):self.verify()

    def test_failed_validation_and_wrong_tree_are_rejected(self):
        self.origin['conclusion']='cancelled'
        with self.assertRaises(RuntimeError):self.verify()
        self.origin['conclusion']='success';self.record['validation']['fingerprint']['tree']='wrong'
        self.record['validation']['key']=common.digest(self.record['validation']['fingerprint'])
        with self.assertRaises(RuntimeError):self.verify()

    def test_candidate_not_built_on_main_is_rejected(self):
        self.build['head_branch']='feature'
        with self.assertRaises(RuntimeError):self.verify()


class InputPolicyTests(unittest.TestCase):
    def test_workflow_declared_inputs_match_the_reviewed_lock(self):
        import ci_preflight
        workflow=yaml.safe_load((ROOT/'.github/workflows/container.yml').read_text())
        ci_preflight.workflow_inputs(workflow)
        bad=copy.deepcopy(workflow)
        bad['jobs']['preflight']['steps'][1]['with']['python-version']='unreviewed'
        with self.assertRaises(RuntimeError):ci_preflight.workflow_inputs(bad)

    def test_removed_base_policy_file_is_not_trusted(self):
        with patch.object(receipts,'policy_files',return_value=['.github/control.py']), \
                patch.object(receipts,'api',side_effect=[{'tree':{'sha':'tree'}}, {'tree':[
                    {'path':'.github/control.py','type':'blob','mode':'100644'},
                    {'path':'.github/removed-test.py','type':'blob','mode':'100644'}]}]):
            with self.assertRaises(RuntimeError):receipts.trusted_policy_at(SHA,'key')


if __name__ == '__main__':
    unittest.main()
