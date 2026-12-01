# Shared helpers for this lab's live checks. check.py runs this file in its own
# globals, so wants(), kubectl(), get() and command() are available here.
import json

NAMESPACE_LABEL = 'io.kubernetes.pod.namespace'


def plain_key(key):
    """Cilium selectors may prefix a label key with its source, such as k8s: or any:."""
    for prefix in ('k8s:', 'any:'):
        if key.startswith(prefix):
            return key[len(prefix):]
    return key


def pod_labels(namespace, name):
    """The labels Cilium sees on a pod: its Kubernetes labels plus its namespace."""
    labels = dict(get('pod', name, namespace)['metadata'].get('labels') or {})
    labels[NAMESPACE_LABEL] = namespace
    return labels


def selector_matches(selector, labels, policy_namespace=None):
    """Apply a Cilium endpoint selector. In a namespaced policy a selector without
    a namespace label matches pods of the policy's own namespace only."""
    selector = selector or {}
    match = {plain_key(key): value for key, value in (selector.get('matchLabels') or {}).items()}
    expressions = [dict(item, key=plain_key(item['key'])) for item in selector.get('matchExpressions') or []]
    names_namespace = NAMESPACE_LABEL in match or any(item['key'] == NAMESPACE_LABEL for item in expressions)
    if policy_namespace and not names_namespace and labels.get(NAMESPACE_LABEL) != policy_namespace:
        return False
    for key, value in match.items():
        if labels.get(key) != value:
            return False
    for expression in expressions:
        key, operator, values = expression['key'], expression['operator'], expression.get('values') or []
        if operator == 'In' and labels.get(key) not in values:
            return False
        if operator == 'NotIn' and key in labels and labels[key] in values:
            return False
        if operator == 'Exists' and key not in labels:
            return False
        if operator == 'DoesNotExist' and key in labels:
            return False
    return True


def ports_of(entry):
    """The ports of one toPorts entry as (port, protocol) pairs."""
    return sorted((str(item.get('port')), item.get('protocol', 'ANY')) for item in entry.get('ports') or [])


def running_pod(namespace, label):
    pods = json.loads(kubectl('-n', namespace, 'get', 'pods', '-l', label, '-o', 'json'))['items']
    pods = [item for item in pods if item['status'].get('phase') == 'Running' and not item['metadata'].get('deletionTimestamp')]
    assert pods, f'No running pod with the label {label} in {namespace}'
    return pods[0]


def curl(namespace, pod, url, *options):
    """Run curl in a client pod with a 5 second limit. Returns (exit code, HTTP status)."""
    result = command(['kubectl', '-n', namespace, 'exec', pod, '--', 'curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', '-m', '5', *options, url], success=False)
    if result.returncode != 0:
        assert 'command terminated with exit code' in result.stderr, f'Could not run curl in {namespace}/{pod}: ' + (result.stderr.strip().splitlines() or ['no output'])[-1]
    return result.returncode, result.stdout.strip()


def expect_status(namespace, pod, url, status, *options):
    code, http = curl(namespace, pod, url, *options)
    assert code == 0 and http == status, f'{namespace}/{pod} must get HTTP {status} from {url}, but curl ended with exit code {code} and HTTP {http or "none"}'


def expect_answer(namespace, pod, url, *options):
    """Any HTTP answer proves the connection was allowed."""
    code, http = curl(namespace, pod, url, *options)
    assert code == 0 and http not in ('', '000'), f'{namespace}/{pod} must get an HTTP answer from {url}, but curl ended with exit code {code}'


def expect_timeout(namespace, pod, url, *options):
    code, http = curl(namespace, pod, url, *options)
    assert code == 28, f'{namespace}/{pod} must time out to {url}, but curl ended with exit code {code} and HTTP {http or "none"}'

NS, OUTPOST = 'starfleet-086-010-03-01', 'outpost-086-010-03-01'
PROBE = f'http://probe.{NS}:9898'


def l7_policy():
    spec = get('ciliumnetworkpolicy', 'probe-l7', NS)['spec']
    probe = running_pod(NS, 'app=probe')['metadata']['name']
    assert selector_matches(spec.get('endpointSelector'), pod_labels(NS, probe), NS), 'The probe-l7 policy must select the probe pods'
    assert not selector_matches(spec.get('endpointSelector'), pod_labels(NS, 'shuttle'), NS), 'The probe-l7 policy must select only the probe pods'
    return spec


if wants('policy-exists'):
    spec = l7_policy()
    rules = spec.get('ingress') or []
    assert rules, 'The policy needs an ingress rule'
    assert not spec.get('egress') and not spec.get('egressDeny') and not spec.get('ingressDeny'), 'Use one ingress allow rule only'
    for rule in rules:
        assert set(rule) <= {'fromEndpoints', 'toPorts'}, 'Name the client with fromEndpoints only'
        peers = rule.get('fromEndpoints') or []
        assert peers, 'Each ingress rule must name its client with fromEndpoints'
        for peer in peers:
            assert selector_matches(peer, pod_labels(NS, 'shuttle'), NS), 'fromEndpoints must select the shuttle pod'
            assert not selector_matches(peer, pod_labels(OUTPOST, 'drifter'), NS), 'fromEndpoints must not select the drifter pod'
        entries = rule.get('toPorts') or []
        assert entries, 'Each ingress rule needs toPorts with TCP 9898'
        for entry in entries:
            assert ports_of(entry) == [('9898', 'TCP')], 'Allow only TCP port 9898'
            http = (entry.get('rules') or {}).get('http') or []
            assert [(item.get('method'), item.get('path')) for item in http] == [('GET', '/healthz')] and all(set(item) <= {'method', 'path'} for item in http), 'The http rule must allow only method GET on path /healthz'
if wants('healthz-allowed'):
    l7_policy()
    expect_status(NS, 'shuttle', PROBE + '/healthz', '200')
if wants('version-denied'):
    l7_policy()
    expect_status(NS, 'shuttle', PROBE + '/version', '403')
    expect_status(NS, 'shuttle', PROBE + '/healthz', '403', '-X', 'POST')
if wants('drifter-blocked'):
    l7_policy()
    expect_timeout(OUTPOST, 'drifter', PROBE + '/healthz')
