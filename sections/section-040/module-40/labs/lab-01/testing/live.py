# Shared helpers for this lab's live checks. check.py runs this file in its own
# globals, so wants(), kubectl(), get(), command() and NAMESPACE are available here.
import json

NS = NAMESPACE
OUTPOST = NS.replace('starfleet-', 'outpost-', 1)


def http_code(namespace, pod, url, *options):
    """Send one bounded request with curl from the client container. Return the status code and curl's exit status."""
    result = command(['kubectl', '-n', namespace, 'exec', pod, '-c', 'client', '--',
                      'curl', '-s', '-m', '5', '-o', '/dev/null', '-w', '%{http_code}', *options, url], success=False)
    return result.stdout.strip(), result.returncode


def expect_code(namespace, pod, url, wanted, *options):
    code, _ = http_code(namespace, pod, url, *options)
    shown = ' '.join(options)
    assert code == wanted, f'{namespace}/{pod} must get HTTP {wanted} from {url} {shown}'.rstrip() + f', but got {code or "no answer"}'


def expect_reset(namespace, pod, url):
    """A plain client that reaches a STRICT sidecar has its connection reset: curl prints 000 and exits with 52 or 56."""
    code, status = http_code(namespace, pod, url)
    assert code == '000' and status in (52, 56), f'{namespace}/{pod} must have its plain connection to {url} reset, but got HTTP {code or "no answer"} (curl exit status {status})'


def has_sidecar(namespace, name):
    """True when the pod runs istio-proxy, as a regular container or as a native sidecar (an init container)."""
    spec = get('pod', name, namespace)['spec']
    names = [item['name'] for item in (spec.get('containers') or []) + (spec.get('initContainers') or [])]
    return 'istio-proxy' in names


def probe_pod():
    items = json.loads(kubectl('-n', NS, 'get', 'pods', '-l', 'app=probe', '-o', 'json'))['items']
    running = [item['metadata']['name'] for item in items
               if item['status'].get('phase') == 'Running' and not item['metadata'].get('deletionTimestamp')]
    assert running, 'The probe pod must be running'
    return running[0]


def selects_probe(spec, kind, name):
    selector = (spec.get('selector') or {}).get('matchLabels') or {}
    assert selector == {'app': 'probe'}, f'The {kind} {name} must select the probe pods with matchLabels app: probe'


def namespace_strict():
    spec = get('peerauthentication', 'default', NS).get('spec') or {}
    assert not spec.get('selector'), 'The PeerAuthentication default must apply to the whole namespace, so it has no selector'
    assert (spec.get('mtls') or {}).get('mode') == 'STRICT', 'The PeerAuthentication default must set mtls.mode to STRICT'
    return spec


def authorization(name, action):
    spec = get('authorizationpolicy', name, NS).get('spec') or {}
    selects_probe(spec, 'AuthorizationPolicy', name)
    assert spec.get('action', 'ALLOW') == action, f'The AuthorizationPolicy {name} must use the action {action}'
    assert spec.get('rules'), f'The AuthorizationPolicy {name} needs rules; a policy without rules matches no request'
    return spec


def sources(rule):
    found = rule.get('from') or []
    assert found, 'Every rule must name a source in from; a rule without from matches every caller'
    return [item.get('source') or {} for item in found]


def operations(rule):
    found = rule.get('to') or []
    assert found, 'Every rule must name an operation in to; a rule without to matches every request'
    return [item.get('operation') or {} for item in found]

URL = f'http://probe.{NS}:9898/'
ISSUER = 'testing@starfleet.example'
PRINCIPAL = ISSUER + '/shuttle-user'


def demo(key):
    value = (get('configmap', 'jwt-demo', NS).get('data') or {}).get(key, '').strip()
    assert value, f'The ConfigMap jwt-demo must keep the key {key}'
    return value


def request_authentication():
    spec = get('requestauthentication', 'probe-jwt', NS).get('spec') or {}
    selects_probe(spec, 'RequestAuthentication', 'probe-jwt')
    rules = [rule for rule in spec.get('jwtRules') or [] if rule.get('issuer') == ISSUER]
    assert rules, 'The RequestAuthentication probe-jwt needs a jwtRules entry with the issuer ' + ISSUER
    expected = {key['n'] for key in json.loads(demo('jwks'))['keys']}
    for rule in rules:
        assert rule.get('jwks'), 'Put the key set from the ConfigMap jwt-demo in the field jwks'
        found = {key.get('n') for key in json.loads(rule['jwks']).get('keys') or []}
        assert found == expected, 'The field jwks must hold the key set from the ConfigMap jwt-demo'


def require_token():
    spec = authorization('probe-require-jwt', 'ALLOW')
    for rule in spec['rules']:
        for source in sources(rule):
            assert source.get('requestPrincipals') == [PRINCIPAL], 'Each source must allow only the request principal ' + PRINCIPAL


if wants('requestauthentication-exists'):
    request_authentication()
    expect_code(NS, 'shuttle', URL, '401', '-H', 'Authorization: Bearer not-a-token')
if wants('require-token-policy'):
    require_token()
if wants('valid-token-allowed'):
    request_authentication()
    require_token()
    expect_code(NS, 'shuttle', URL, '200', '-H', 'Authorization: Bearer ' + demo('token'))
if wants('missing-token-denied'):
    require_token()
    expect_code(NS, 'shuttle', URL, '403')
