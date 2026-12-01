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

APP = f'http://probe.{NS}:9898/healthz'
METRICS = f'http://probe.{NS}:9797/metrics'


def mutual_rule():
    spec = get('destinationrule', 'probe', NS).get('spec') or {}
    assert spec.get('host') in (f'probe.{NS}.svc.cluster.local', f'probe.{NS}', 'probe'), 'The DestinationRule probe must keep the host of the probe Service'
    policy = spec.get('trafficPolicy') or {}
    mode = (policy.get('tls') or {}).get('mode')
    assert mode == 'ISTIO_MUTUAL', f'The DestinationRule probe must set trafficPolicy.tls.mode to ISTIO_MUTUAL, not {mode}'
    for item in policy.get('portLevelSettings') or []:
        port_mode = (item.get('tls') or {}).get('mode')
        assert port_mode in (None, 'ISTIO_MUTUAL'), f'A port-level setting in the DestinationRule probe still sets tls.mode {port_mode}'


def metrics_policy():
    spec = get('peerauthentication', 'probe-metrics', NS).get('spec') or {}
    selects_probe(spec, 'PeerAuthentication', 'probe-metrics')
    assert (spec.get('mtls') or {}).get('mode') == 'STRICT', 'The PeerAuthentication probe-metrics must keep mtls.mode STRICT for the workload'
    ports = {str(port): (value or {}).get('mode') for port, value in (spec.get('portLevelMtls') or {}).items()}
    assert ports == {'9797': 'PERMISSIVE'}, f'portLevelMtls must set only port 9797 to PERMISSIVE, found {ports}'


if wants('shuttle-reaches-probe'):
    mutual_rule()
    expect_code(NS, 'shuttle', APP, '200')
if wants('metrics-policy'):
    metrics_policy()
if wants('drifter-reads-metrics'):
    metrics_policy()
    expect_code(OUTPOST, 'drifter', METRICS, '200')
if wants('drifter-refused-on-app-port'):
    metrics_policy()
    namespace_strict()
    expect_reset(OUTPOST, 'drifter', APP)
