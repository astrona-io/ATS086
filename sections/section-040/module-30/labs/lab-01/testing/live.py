# Shared helpers for this lab's live checks. check.py runs this file in its own
# globals, so wants(), kubectl(), get(), command() and NAMESPACE are available here.
import json

NS = NAMESPACE
SHUTTLE = f'system:serviceaccount:{NS}:shuttle'
SCOUT = f'system:serviceaccount:{NS}:scout'
TOKEN_DIRECTORY = '/var/run/secrets/kubernetes.io/serviceaccount'
API_CALL = (f'curl -s -m 5 -o /dev/null -w "%{{http_code}}" --cacert {TOKEN_DIRECTORY}/ca.crt '
            f'-H "Authorization: Bearer $(cat {TOKEN_DIRECTORY}/token)" '
            f'https://kubernetes.default.svc/api/v1/namespaces/{NS}/pods')


def can(user, verb, resource):
    """Ask the API server whether a subject may do something; kubectl prints yes or no."""
    result = command(['kubectl', 'auth', 'can-i', verb, resource, '-n', NS, '--as', user], success=False)
    return result.stdout.strip() == 'yes'


def api_code(pod):
    result = command(['kubectl', '-n', NS, 'exec', pod, '-c', 'client', '--', 'sh', '-c', API_CALL], success=False)
    return result.stdout.strip() or 'no answer'


def role():
    rules = get('role', 'pod-reader', NS).get('rules') or []
    assert rules, 'The Role pod-reader needs a rule'
    for rule in rules:
        assert rule.get('apiGroups') == [''], 'The Role pod-reader must use the core API group ""'
        assert rule.get('resources') == ['pods'], 'The Role pod-reader must name only the resource pods'
        assert sorted(rule.get('verbs') or []) == ['get', 'list'], 'The Role pod-reader must allow only get and list'
        assert not rule.get('resourceNames'), 'Do not limit the Role to single pod names'


def binding():
    item = get('rolebinding', 'shuttle-pod-reader', NS)
    reference = item.get('roleRef') or {}
    assert (reference.get('kind'), reference.get('name')) == ('Role', 'pod-reader'), 'The RoleBinding must refer to the Role pod-reader'
    subjects = [(subject.get('kind'), subject.get('name'), subject.get('namespace')) for subject in item.get('subjects') or []]
    assert subjects == [('ServiceAccount', 'shuttle', NS)], 'The RoleBinding must name only the ServiceAccount shuttle in ' + NS


if wants('role-pod-reader'):
    role()
if wants('binding-shuttle'):
    binding()
    assert can(SHUTTLE, 'list', 'pods') and can(SHUTTLE, 'get', 'pods'), 'shuttle must be able to get and list pods'
    assert not can(SHUTTLE, 'delete', 'pods'), 'shuttle must not be able to delete pods'
    assert not can(SHUTTLE, 'get', 'secrets'), 'shuttle must not be able to read secrets'
if wants('scout-has-no-access'):
    binding()
    assert not can(SCOUT, 'list', 'pods'), 'scout must not be able to list pods'
    for item in json.loads(kubectl('-n', NS, 'get', 'rolebinding', '-o', 'json'))['items']:
        names = [subject.get('name') for subject in item.get('subjects') or []]
        assert 'scout' not in names, 'No RoleBinding may name scout: ' + item['metadata']['name']
if wants('pod-call-returns-200'):
    binding()
    code = api_code('shuttle')
    assert code == '200', f'The API call from the pod shuttle must return HTTP 200, but got {code}'
    code = api_code('scout')
    assert code == '403', f'The API call from the pod scout must return HTTP 403, but got {code}'
