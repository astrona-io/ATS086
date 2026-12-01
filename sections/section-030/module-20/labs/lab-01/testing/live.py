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

NS = 'starfleet-086-030-02-01'
HOST = 'bridge.example.test'


def bridge():
    gateway = get('gateway', 'bridge', NS)
    assert gateway['spec'].get('gatewayClassName') == 'eg', 'Gateway bridge must use the GatewayClass eg'
    annotations = gateway['metadata'].get('annotations') or {}
    assert annotations.get('cert-manager.io/cluster-issuer') == 'starfleet-ca', 'Gateway bridge needs the annotation cert-manager.io/cluster-issuer: starfleet-ca'
    terminate_listener(gateway, 'https', 443, HOST, 'bridge-tls', NS, NS)
    return gateway


def certificate():
    item = get('certificate', 'bridge-tls', NS)
    owners = item['metadata'].get('ownerReferences') or []
    assert any(owner.get('kind') == 'Gateway' and owner.get('name') == 'bridge' for owner in owners), 'cert-manager must create the Certificate bridge-tls from the Gateway; do not create it by hand'
    issuer = item['spec'].get('issuerRef') or {}
    assert issuer.get('name') == 'starfleet-ca' and issuer.get('kind') == 'ClusterIssuer', 'The Certificate must use the ClusterIssuer starfleet-ca'
    assert HOST in (item['spec'].get('dnsNames') or []), 'The Certificate must cover ' + HOST
    return item


if wants('gateway-annotated'):
    bridge()
if wants('certificate-ready'):
    bridge()
    item = certificate()
    assert is_true(item, 'Ready'), 'Certificate bridge-tls is not Ready: ' + condition(item, 'Ready').get('message', 'no condition yet')
if wants('secret-is-tls'):
    bridge()
    certificate()
    secret = get('secret', 'bridge-tls', NS)
    assert secret.get('type') == 'kubernetes.io/tls', 'Secret bridge-tls must have the type kubernetes.io/tls'
    annotations = secret['metadata'].get('annotations') or {}
    assert annotations.get('cert-manager.io/issuer-name') == 'starfleet-ca' and annotations.get('cert-manager.io/issuer-kind') == 'ClusterIssuer', 'Secret bridge-tls must be issued by the ClusterIssuer starfleet-ca'
    assert secret_text('bridge-tls', NS, 'tls.crt').startswith('-----BEGIN CERTIFICATE-----'), 'Secret bridge-tls holds no certificate'
if wants('https-with-ca-issuer'):
    gateway = bridge()
    certificate()
    expect_gateway_programmed(gateway)
    expect_listener_ready(gateway, 'https')
    address = proxy_address('bridge', NS)
    output, error = curl(NS, '--cacert', '/etc/starfleet-ca/ca.crt', '--resolve', f'{HOST}:443:{address}', f'https://{HOST}/healthz')
    assert output.startswith('200'), f'https://{HOST}/healthz must return 200 with a certificate from starfleet-ca, got {output!r}: {error}'
