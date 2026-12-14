"""No-model regression for full pretrial admission and fresh per-action integrity."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from degradation_lab.io import sha256
from downstream_eval.integration.request_budget import BudgetStop,Ledger
from downstream_eval.sgb.corrected_skill import live_admission as live


class LiveAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(tempfile.mkdtemp(prefix=self._testMethodName+'-',dir=os.environ['CORRECTED_SKILL_TEST_TMP']))
        self.output=self.root/'fixture';self.output.mkdir()
        self.asset=self.output/'frozen.txt';self.asset.write_text('frozen',encoding='utf-8')
        self.proof=self.output/'human.json';self.proof.write_text('OFFLINE_FIXTURE_ONLY',encoding='utf-8')
        self.grant=self.output/'authorization.json'
        self.grant.write_text(json.dumps({'approval_evidence':{
            'path':self.proof.relative_to(self.root).as_posix(),'sha256':sha256(self.proof)}}),encoding='utf-8')
        self.policy={'scope':'OFFLINE_FIXTURE_ONLY','order':['A1'],'trials':{'A1':'offline-trial'},
            'files':{str(self.asset):sha256(self.asset),str(self.grant):sha256(self.grant)},
            'budget':{'max_input_tokens_per_request':20000,'max_input_tokens_total':100000},
            'per_trial_limit':6,'global_limit':36}
        self.ledger=Ledger.create(self.output/'fixture-budget.sqlite3',self.policy)
        self.lease=self.ledger.begin('A1','offline-trial')
        lease=patch.dict(os.environ,{'P1_BUDGET_LEASE':self.lease})
        lease.start();self.addCleanup(lease.stop)
        full=patch.object(live,'admission',return_value=(
            {'experiment_id':'OFFLINE'},self.ledger,{'A1':{'trial_name':'offline-trial'}}))
        self.full=full.start();self.addCleanup(full.stop)
        self.guard=live.LiveAdmission(self.root,self.output,'A1')
        for name in ('socket.socket.connect','socket.socket.connect_ex','socket.getaddrinfo'):
            blocker=patch(name,side_effect=AssertionError('No real network'))
            blocker.start();self.addCleanup(blocker.stop)

    def tearDown(self):
        self.assertEqual(self.ledger.snapshot()['global_reserved_attempts'],0)

    def test_full_gate_once_live_checks_every_time(self):
        self.full.assert_called_once_with(self.root,self.output,'A1')
        with patch.object(live,'sha256',wraps=sha256) as hashed:
            for _ in range(4):self.assertIs(self.guard(),self.ledger)
            self.assertEqual(hashed.call_count,4*(len(self.policy['files'])+1))
        self.full.assert_called_once()
        self.ledger.attach('A1','offline-trial',self.lease)
        self.assertIs(self.guard(),self.ledger)

    def test_full_gate_failure_never_creates_live_admission(self):
        self.full.side_effect=BudgetStop('real origin Gate denied')
        with self.assertRaisesRegex(BudgetStop,'origin Gate denied'):
            live.LiveAdmission(self.root,self.output,'A1')

    def test_frozen_change_is_rejected(self):
        self.guard()
        self.asset.write_text('changed after prior PASS',encoding='utf-8')
        with self.assertRaisesRegex(BudgetStop,'frozen execution file changed'):self.guard()

    def test_approval_change_is_rejected(self):
        self.guard()
        self.proof.write_text('REVOKED',encoding='utf-8')
        with self.assertRaisesRegex(BudgetStop,'human approval changed'):self.guard()

    def test_halt_and_bad_lease_are_rejected(self):
        with patch.dict(os.environ,{'P1_BUDGET_LEASE':'wrong'}):
            with self.assertRaises(BudgetStop):self.guard()
        with self.ledger.transaction() as db:db.execute("UPDATE policy SET halt='fixture-stop'")
        with self.assertRaisesRegex(BudgetStop,'experiment stopped'):self.guard()

    def test_policy_or_owner_change_is_rejected(self):
        changed=dict(self.policy,scope='other-experiment')
        with self.ledger.transaction() as db:db.execute('UPDATE policy SET data=?',(json.dumps(changed),))
        with self.assertRaisesRegex(BudgetStop,'policy changed'):self.guard()
        with self.ledger.transaction() as db:
            db.execute('UPDATE policy SET data=?',(json.dumps(self.policy),))
            db.execute('UPDATE arms SET pid=?',(os.getpid()+100000,))
        with self.assertRaisesRegex(BudgetStop,'another process'):self.guard()

    def test_replaced_grant_and_missing_file_are_rejected(self):
        original=self.grant.read_bytes()
        self.grant.write_text('{}',encoding='utf-8')
        with self.assertRaisesRegex(BudgetStop,'frozen execution file changed'):self.guard()
        self.grant.write_bytes(original)
        self.asset.unlink()
        with self.assertRaisesRegex(BudgetStop,'evidence unavailable'):self.guard()

    def test_wrong_trial_and_consumed_trial_are_rejected(self):
        with self.ledger.transaction() as db:db.execute("UPDATE arms SET trial='other-trial'")
        with self.assertRaises(BudgetStop):self.guard()
        with self.ledger.transaction() as db:
            db.execute("UPDATE arms SET trial='offline-trial',state='DONE'")
        with self.assertRaises(BudgetStop):self.guard()

    def test_cached_expected_policy_cannot_follow_database_tampering(self):
        changed=json.loads(json.dumps(self.policy))
        changed['files'][str(self.asset)]='0'*64
        with self.ledger.transaction() as db:db.execute('UPDATE policy SET data=?',(json.dumps(changed),))
        with self.assertRaisesRegex(BudgetStop,'policy changed'):self.guard()


if __name__=='__main__':
    unittest.main()
