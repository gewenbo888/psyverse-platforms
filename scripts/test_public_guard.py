"""Synthetic cases only. Never store an incident sample in this repository."""
import json
import unittest

from public_guard import PrivateData, check_python, check_text, directory_data


def page(**item):
    data = {'platforms': [item], 'devResources': [{'account': ''}],
            'twitterAccounts': [], 'manifestos': {}}
    return '\n'.join(f'const {key} = {json.dumps(value)};' for key, value in data.items())


class GuardTest(unittest.TestCase):
    def test_public_copy(self):
        directory_data(page(name='Example', desc='请在官方网站注册。', url='https://example.org/'))
        check_python('token = os.environ["TEST_TOKEN"]')

    def test_description(self):
        for candidate in ('凭据 demo / example', '账号密码：示例',
                          'Credentials: sample', 'fake' + '@example.invalid',
                          'sample' + '!test', 'PWD=placeholder'):
            with self.subTest(kind='synthetic'), self.assertRaises(PrivateData) as err:
                directory_data(page(desc=candidate))
            self.assertNotIn(candidate, str(err.exception))

    def test_unexpected_fields_and_duplicate_sources(self):
        for source in (page(account='example'), page(new_field='test'), page() + page(),
                       page().replace('"account": ""', '"account":"test","account":""'),
                       page().replace('const platforms = ', 'const platforms = ?')):
            with self.assertRaises(PrivateData):
                directory_data(source)

    def test_derived_content(self):
        for fragment in ('https://demo:sample@example.invalid/', 'access_token=example',
                         'sample%40example.invalid', 'sample&#33;test'):
            with self.assertRaises(PrivateData):
                check_text(fragment)

    def test_private_material_in_free_text(self):
        for candidate in ('a' * 60, '7' * 64, 'nsec1' + 'q' * 58,
                          'ghp_' + 't' * 36, 'sk-' + 'g' * 46,
                          'priv_hex="synthetic"', 'demo%2540example.invalid'):
            with self.assertRaises(PrivateData):
                check_text(candidate)

    def test_literal_secrets(self):
        for statement in ('password = "example"', 'priv_hex = "example"',
                          'payload = {"access_token":"example"}'):
            with self.assertRaises(PrivateData):
                check_python(statement)


if __name__ == '__main__':
    unittest.main()
