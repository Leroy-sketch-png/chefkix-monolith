import unittest

from member_audit_handoff_publication import permitted_path, scan_patch_lines


class PublicationAuditTests(unittest.TestCase):
    def test_scope_rejects_private_and_traversal_paths(self):
        self.assertTrue(permitted_path('fe', 'src/components/scan/IngredientScanner.tsx'))
        for name in ('../src/components/scan/a.ts', 'src/components/scan/.env',
                     'src/components/scan/private-inputs/a.ts', 'src/components/scan/model.pt'):
            self.assertFalse(permitted_path('fe', name))

    def test_findings_do_not_include_secret_values(self):
        token = 'ghp_' + 'A' * 30
        findings = scan_patch_lines('+' + token + '\n')
        self.assertEqual(findings, [{'patchLine': 1, 'rule': 'github_token'}])
        self.assertNotIn(token, str(findings))
        self.assertEqual(scan_patch_lines('-' + token), findings)
        self.assertEqual(scan_patch_lines(' ' + token), findings)


if __name__ == '__main__':
    unittest.main()
