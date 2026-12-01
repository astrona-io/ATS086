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

NS, OUTPOST = 'starfleet-086-010-04-01', 'outpost-086-010-04-01'
PROBE = f'http://probe.{NS}:9898/healthz'


def network_policies(namespace):
    return json.loads(kubectl('-n', namespace, 'get', 'networkpolicy', '-o', 'json'))['items']


def allow_policy():
    """The fixed allow policy: it selects the probe pods and admits shuttle on TCP 9898."""
    spec = get('networkpolicy', 'allow-shuttle-to-probe', NS)['spec']
    probe = running_pod(NS, 'app=probe')['metadata']['name']
    assert selector_matches(spec.get('podSelector'), pod_labels(NS, probe), NS), 'allow-shuttle-to-probe must select the probe pods'
    rules = spec.get('ingress') or []
    assert rules, 'allow-shuttle-to-probe needs an ingress rule'
    for rule in rules:
        peers = rule.get('from') or []
        assert peers, 'Each ingress rule must name its client'
        for peer in peers:
            assert set(peer) == {'podSelector'}, 'Admit the client with a podSelector only'
            assert selector_matches(peer['podSelector'], pod_labels(NS, 'shuttle'), NS), 'The from entry must select the shuttle pod (check the label value)'
        ports = sorted((item.get('protocol', 'TCP'), str(item.get('port'))) for item in rule.get('ports') or [])
        assert ports == [('TCP', '9898')], 'The rule must allow TCP 9898, the port the probe container listens on'
    return spec


if wants('allow-policy-fixed'):
    spec = allow_policy()
    assert spec.get('policyTypes') == ['Ingress'], 'allow-shuttle-to-probe must cover ingress only'
if wants('shuttle-reaches-probe'):
    allow_policy()
    expect_status(NS, 'shuttle', PROBE, '200')
if wants('drifter-blocked'):
    allow_policy()
    expect_timeout(OUTPOST, 'drifter', PROBE)
if wants('default-deny-kept'):
    allow_policy()
    spec = get('networkpolicy', 'default-deny-ingress', NS)['spec']
    assert not (spec.get('podSelector') or {}).get('matchLabels') and not (spec.get('podSelector') or {}).get('matchExpressions'), 'default-deny-ingress must still select every pod'
    assert spec.get('policyTypes') == ['Ingress'] and not spec.get('ingress'), 'default-deny-ingress must still isolate ingress with no rules'
    assert sorted(item['metadata']['name'] for item in network_policies(NS)) == ['allow-shuttle-to-probe', 'default-deny-ingress'], 'Keep only the two policies in ' + NS
    assert not network_policies(OUTPOST), 'Do not create policies in ' + OUTPOST
    assert not json.loads(kubectl('get', 'ciliumnetworkpolicy', '-A', '-o', 'json'))['items'], 'Fix the NetworkPolicy; do not add a CiliumNetworkPolicy'
