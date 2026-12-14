"""Repeat live integrity/lease checks after the full origin Gate admitted this Trial."""
import os
from pathlib import Path

from degradation_lab.io import inside, read, sha256
from downstream_eval.integration.request_budget import BudgetStop
from .contract import admission, require


class LiveAdmission:
    def __init__(self, root, output, label):
        # Full real Gate remains mandatory before native setup/model timeouts.
        self.plan, self.ledger, self.configs = admission(root, output, label)
        self.label = label
        self.trial = self.configs[label]['trial_name']
        with self.ledger.transaction() as db:
            self.expected_policy = self.ledger.policy(db)
        self.files = dict(self.expected_policy['files'])
        grant = read(Path(output)/'authorization.json')
        proof = grant['approval_evidence']
        self.approval_path = inside(root, proof['path'])
        self.approval_hash = proof['sha256']

    def __call__(self):
        # Never cache file contents, authorization validity, or a previous PASS.
        with self.ledger.transaction() as db:
            require(self.ledger.policy(db)==self.expected_policy, 'live ledger policy changed')
            self.ledger.check_parent(self.expected_policy)
            require(not db.execute('SELECT halt FROM policy').fetchone()[0], 'live experiment stopped')
            owner = self.ledger.owner(db,self.label,self.trial,
                                      os.environ.get('P1_BUDGET_LEASE',''),attached=False)
            require(owner['pid'] in (None,os.getpid()), 'live Trial belongs to another process')
        try:
            for path, expected in self.files.items():
                require(sha256(path)==expected, 'live frozen execution file changed: '+path)
            require(sha256(self.approval_path)==self.approval_hash, 'live human approval changed')
        except OSError as error:
            raise BudgetStop('CorrectedSkill: live admission evidence unavailable: '+str(error)) from None
        return self.ledger
