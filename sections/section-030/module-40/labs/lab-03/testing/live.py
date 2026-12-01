# Shared helpers for this lab's live checks. check.py runs this file in its own
# globals, so wants(), kubectl(), get() and command() are available here.
import base64
import json

PROXY_NAMESPACE = 'envoy-gateway-system'


def condition(item, kind):
    """The condition of this type from an object's status or a status entry."""
    conditions = item.get('conditions') or (item.get('status') or {}).get('conditions') or []
    for entry in conditions:
        if entry.get('type') == kind:
            return entry
    return {}


def is_true(item, kind):
    return condition(item, kind).get('status') == 'True'


def listener(gateway, name):
    for entry in gateway['spec'].get('listeners') or []:
        if entry.get('name') == name:
            return entry
    raise AssertionError(f'Gateway {gateway["metadata"]["name"]} has no listener named {name}')


def listener_status(gateway, name):
    for entry in (gateway.get('status') or {}).get('listeners') or []:
        if entry.get('name') == name:
            return entry
    raise AssertionError(f'Listener {name} of Gateway {gateway["metadata"]["name"]} has no status yet')


def expect_listener_ready(gateway, name):
    state = listener_status(gateway, name)
    for kind in ('Accepted', 'ResolvedRefs', 'Programmed'):
        assert is_true(state, kind), f'Listener {name} is not {kind}: ' + condition(state, kind).get('message', 'no condition yet')
    return state


def expect_gateway_programmed(gateway):
    assert is_true(gateway, 'Programmed'), 'Gateway bridge is not Programmed: ' + condition(gateway, 'Programmed').get('message', 'no condition yet')


def is_secret_ref(ref, name, namespace, gateway_namespace):
    return (ref.get('name') == name and ref.get('kind', 'Secret') == 'Secret' and ref.get('group', '') == ''
            and ref.get('namespace', gateway_namespace) == namespace)


def terminate_listener(gateway, name, port, hostname, secret, secret_namespace, gateway_namespace):
    entry = listener(gateway, name)
    assert entry.get('protocol') == 'HTTPS', f'Listener {name} must use the protocol HTTPS'
    assert entry.get('port') == port, f'Listener {name} must listen on port {port}'
    assert entry.get('hostname') == hostname, f'Listener {name} must use the host name {hostname}'
    tls = entry.get('tls') or {}
    assert tls.get('mode', 'Terminate') == 'Terminate', f'Listener {name} must terminate TLS'
    refs = tls.get('certificateRefs') or []
    assert len(refs) == 1 and is_secret_ref(refs[0], secret, secret_namespace, gateway_namespace), f'Listener {name} must reference only the Secret {secret} in {secret_namespace}'
    same = ((entry.get('allowedRoutes') or {}).get('namespaces') or {}).get('from', 'Same')
    assert same == 'Same', f'Listener {name} must admit routes from the same namespace only'
    return entry


def parent_status(route, gateway):
    for parent in (route.get('status') or {}).get('parents') or []:
        if parent.get('parentRef', {}).get('name') == gateway:
            return parent
    raise AssertionError(f'{route["kind"]} {route["metadata"]["name"]} has no status from Gateway {gateway} yet')


def expect_route_accepted(route, gateway):
    parent = parent_status(route, gateway)
    for kind in ('Accepted', 'ResolvedRefs'):
        assert is_true(parent, kind), f'{route["kind"]} {route["metadata"]["name"]} is not {kind}: ' + condition(parent, kind).get('message', 'no condition yet')


def backend_refs(route):
    return [ref for rule in route['spec'].get('rules') or [] for ref in rule.get('backendRefs') or []]


def only_backend(route, name, port):
    refs = backend_refs(route)
    assert refs and all(ref.get('name') == name and ref.get('port') == port and ref.get('kind', 'Service') == 'Service' for ref in refs), f'{route["kind"]} {route["metadata"]["name"]} must send traffic only to the Service {name} on port {port}'


def proxy_address(gateway, namespace):
    selector = f'gateway.envoyproxy.io/owning-gateway-name={gateway},gateway.envoyproxy.io/owning-gateway-namespace={namespace}'
    items = json.loads(kubectl('-n', PROXY_NAMESPACE, 'get', 'service', '-l', selector, '-o', 'json'))['items']
    assert items, f'Gateway {gateway} has no proxy Service yet'
    return items[0]['spec']['clusterIP']


def curl(namespace, *args):
    """Run curl in the shuttle pod. Returns '<status> <redirect>' and the last error line."""
    result = command(['kubectl', '-n', namespace, 'exec', 'shuttle', '--', 'curl', '-sS', '-m', '8', '-o', '/dev/null',
                      '-w', '%{http_code} %{redirect_url}', *args], success=False)
    return result.stdout.strip(), (result.stderr.strip().splitlines() or ['no error'])[-1]


def secret_text(name, namespace, key):
    data = get('secret', name, namespace).get('data') or {}
    assert key in data, f'Secret {name} has no key {key}'
    return base64.b64decode(data[key]).decode()

NS = 'starfleet-086-030-04-03'
HOST = 'bridge.example.test'
CLIENT = ['--cacert', '/etc/bridge-ca/ca.crt', '--resolve']


def bridge():
    gateway = get('gateway', 'bridge', NS)
    terminate_listener(gateway, 'https', 443, HOST, 'bridge-tls', NS, NS)
    frontend = ((gateway['spec'].get('tls') or {}).get('frontend') or {})
    validation = (frontend.get('default') or {}).get('validation') or {}
    refs = validation.get('caCertificateRefs') or []
    assert len(refs) == 1 and refs[0].get('kind') == 'ConfigMap' and refs[0].get('group', '') == '' and refs[0].get('name') == 'client-ca' and refs[0].get('namespace', NS) == NS, 'Gateway bridge must validate client certificates with only the ConfigMap client-ca in spec.tls.frontend.default.validation'
    assert validation.get('mode', 'AllowValidOnly') == 'AllowValidOnly', 'Gateway bridge must allow only valid client certificates (mode AllowValidOnly)'
    assert not frontend.get('perPort'), 'Use the default validation for every HTTPS listener; remove perPort'
    return gateway


def request(*extra):
    address = proxy_address('bridge', NS)
    return curl(NS, '--cacert', '/etc/bridge-ca/ca.crt', '--resolve', f'{HOST}:443:{address}', *extra, f'https://{HOST}/healthz')


if wants('frontend-validation'):
    bridge()
if wants('gateway-programmed'):
    gateway = bridge()
    expect_gateway_programmed(gateway)
    assert condition(gateway, 'ResolvedRefs').get('status') != 'False', 'Gateway bridge cannot resolve the ConfigMap client-ca: ' + condition(gateway, 'ResolvedRefs').get('message', '')
    expect_listener_ready(gateway, 'https')
if wants('client-without-cert-rejected'):
    gateway = bridge()
    expect_gateway_programmed(gateway)
    output, error = request()
    assert not output.startswith('200'), 'A request without a client certificate must be refused, but it got 200'
if wants('client-with-cert-works'):
    gateway = bridge()
    expect_gateway_programmed(gateway)
    output, error = request('--cert', '/etc/shuttle-client/tls.crt', '--key', '/etc/shuttle-client/tls.key')
    assert output.startswith('200'), f'A request with the client certificate must return 200, got {output!r}: {error}'
