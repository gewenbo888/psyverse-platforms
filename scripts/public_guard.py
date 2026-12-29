"""Check publishable content without echoing records, URLs or secret values."""
import ast
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {
    'platforms': {'id', 'name', 'category', 'lang', 'langLabel', 'method', 'desc',
                  'url', 'post_url', 'modality', 'status', 'authorCandidate'},
    'devResources': {'id', 'name', 'category', 'account', 'badge', 'role', 'url', 'desc'},
    'twitterAccounts': {'id', 'handle', 'role', 'browser', 'note', 'url'},
}
PRIVATE_FIELD = re.compile(
    r'(?i)^(?:account|email|login|password|passwd|pwd|passphrase|api[_-]?key|token|access[_-]?token|'
    r'secret|private[_-]?key|priv_hex|client[_-]?secret|credentials?|密码|凭据|口令|令牌|密钥)$')
SIGNALS = (
    # Public Nostr event IDs and document references also use 64 hex characters.
    re.compile(r'(?i)(?<![a-z0-9/~=>])[a-f0-9]{64}(?![a-z0-9])'),
    re.compile(r'(?i)(?:priv_hex|private[_ -]?key|nsec|私钥|secret|签名密钥).{0,30}[a-f0-9]{64}'),
    re.compile(r'(?i)(?<![a-z0-9])(?:[a-f0-9]{60}|nsec1[a-z0-9]{58})(?![a-z0-9])'),
    re.compile(r'(?i)\b(?:gh[pousr]_[a-z0-9]{30,}|github_pat_[a-z0-9_]{40,}|sk-[a-z0-9_-]{24,})\b'),
    re.compile(r'(?i)(?:account|email|login|priv_hex|passphrase|密码|密钥|令牌)["\']?\s*[:：=]\s*["\'][^"\'\s]+'),
    re.compile(r'(?i)(?:凭据|凭证|登录信息|账号密码|credentials?)\s*[:：=]'),
    re.compile(r'(?i)(?:凭据|凭证|登录信息|账号密码|credentials?)\s+[^\s，。；<>]{1,90}\s+[/|]\s*\S+'),
    re.compile(r'(?i)(?:password|passwd|passphrase|pwd|api[_ -]?key|access[_ -]?token|'
               r'private[_ -]?key|client[_ -]?secret|token|secret|密码|口令|令牌|密钥)'
               r"""["']?\s*[:：=]\s*["']?[a-z0-9_!@#$%.+/-]{6,}"""),
    re.compile(r'(?i)https?://[^/\s:@<>]+:[^/\s@<>]+@'),
    re.compile(r'(?i)\bBearer\s+[\w.+/=-]{12,}|-----BEGIN (?:\w+ )?PRIVATE KEY-----'),
    re.compile(r'[A-Za-z0-9]![A-Za-z0-9]'),
    re.compile(r'(?i)[\w.%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b'),
)


class PrivateData(ValueError):
    """Always use a fixed message, never the offending source text."""


def check_text(text):
    value = text
    for _ in range(3):
        if any(rule.search(value) for rule in SIGNALS):
            raise PrivateData('Possible private information in public content.')
        decoded = unquote(html.unescape(value))
        if decoded == value:
            break
        value = decoded


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise PrivateData('Duplicate directory field.')
    return dict(pairs)


def check_values(value):
    if isinstance(value, dict):
        for key, field in value.items():
            if PRIVATE_FIELD.fullmatch(key) and field not in (None, ''):
                raise PrivateData('Nonempty private field.')
            check_values(field)
    elif isinstance(value, list):
        for item in value:
            check_values(item)
    elif isinstance(value, str):
        check_text(value)


def directory_data(source):
    check_text(source)
    result = {}
    for name in (*FIELDS, 'manifestos'):
        matches = list(re.finditer(r'\b(?:const|let|var)\s+' + name + r'\s*=\s*', source))
        if len(matches) != 1:
            raise PrivateData('Missing or duplicate data block: ' + name)
        try:
            rows, _ = json.JSONDecoder(object_pairs_hook=unique_fields).raw_decode(source, matches[0].end())
        except json.JSONDecodeError:
            raise PrivateData('Invalid directory data: ' + name) from None
        if name in FIELDS:
            if not isinstance(rows, list) or any(
                    not isinstance(r, dict) or set(r) - FIELDS[name] for r in rows):
                raise PrivateData('Unreviewed fields in ' + name)
        check_values(rows)
        result[name] = rows
    return result


def check_python(source):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        raise PrivateData('Cannot check Python source.') from None
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and PRIVATE_FIELD.fullmatch(t.id) for t in targets):
                if isinstance(node.value, ast.Constant) and node.value.value:
                    raise PrivateData('Credential literal in Python source.')
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if (isinstance(key, ast.Constant) and isinstance(key.value, str)
                        and PRIVATE_FIELD.fullmatch(key.value)
                        and isinstance(value, ast.Constant) and value.value):
                    raise PrivateData('Credential literal in Python mapping.')


def check_repository(staged=False):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT)

    count = 0
    paths = git('ls-files', '-z').decode().split('\0')
    for path in paths:
        if not path.endswith(('.html', '.js', '.txt', '.xml', '.json', '.md', '.py')):
            continue
        source = (git('show', ':' + path).decode() if staged else
                  (ROOT / path).read_text(encoding='utf-8'))
        try:
            if path == 'index.html':
                directory_data(source)
            elif path.endswith('.py'):
                check_python(source)
            else:
                check_text(source)
        except PrivateData as error:
            raise PrivateData(f'{path}: {error}') from None
        count += 1
    if 'index.html' not in paths:
        raise PrivateData('Missing directory source.')
    return count


if __name__ == '__main__':
    try:
        n = check_repository('--staged' in sys.argv)
    except PrivateData as error:
        raise SystemExit(str(error))
    print(f'Public content checks passed for {n} text files.')
