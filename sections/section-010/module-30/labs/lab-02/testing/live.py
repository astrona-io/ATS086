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

NS, OUTPOST = 'starfleet-086-010-03-02', 'outpost-086-010-03-02'
PROBE = f'http://probe.{NS}:9898/healthz'
WORLD = 'http://1.1.1.1/'


def api_server_url():
    """The API server address behind the kubernetes Service, taken from its EndpointSlice."""
    slices = json.loads(kubectl('-n', 'default', 'get', 'endpointslices', '-l', 'kubernetes.io/service-name=kubernetes', '-o', 'json'))['items']
    assert slices and slices[0].get('endpoints'), 'The kubernetes Service has no endpoints'
    address = slices[0]['endpoints'][0]['addresses'][0]
    port = slices[0]['ports'][0]['port']
    return f'https://{address}:{port}/version'


def entities(rules, field):
    found = set()
    for rule in rules or []:
        found |= set(rule.get(field) or [])
    return found


def lockdown_policy():
    spec = get('ciliumclusterwidenetworkpolicy', 'starfleet-lockdown', None)['spec']
    selector = spec.get('endpointSelector')
    probe = running_pod(NS, 'app=probe')['metadata']['name']
    for namespace, name in ((NS, probe), (NS, 'shuttle')):
        assert selector_matches(selector, pod_labels(namespace, name)), f'The policy must select pod {name} in {NS}'
    assert not selector_matches(selector, pod_labels(OUTPOST, 'drifter')), 'The policy must not select pods in ' + OUTPOST
    dns = running_pod('kube-system', 'k8s-app=kube-dns')['metadata']['name']
    assert not selector_matches(selector, pod_labels('kube-system', dns)), 'The policy must not select pods in kube-system'
    return spec


if wants('lockdown-policy'):
    spec = lockdown_policy()
    for field in ('ingress', 'ingressDeny', 'egress', 'egressDeny'):
        assert spec.get(field), f'The policy needs an {field} section'
    for namespace in (NS, OUTPOST):
        others = json.loads(kubectl('-n', namespace, 'get', 'networkpolicy,ciliumnetworkpolicy', '-o', 'json'))['items']
        assert not others, 'Do not create other policies in ' + namespace
    names = [item['metadata']['name'] for item in json.loads(kubectl('get', 'ciliumclusterwidenetworkpolicy', '-o', 'json'))['items']]
    assert names == ['starfleet-lockdown'], 'Create only the starfleet-lockdown clusterwide policy'
if wants('outpost-denied'):
    spec = lockdown_policy()
    peers = [peer for rule in spec.get('ingressDeny') or [] for peer in rule.get('fromEndpoints') or []]
    assert any(selector_matches(peer, pod_labels(OUTPOST, 'drifter')) for peer in peers), 'ingressDeny must name the pods of ' + OUTPOST + ' with fromEndpoints'
    assert not any(selector_matches(peer, pod_labels(NS, 'shuttle')) for peer in peers), 'ingressDeny must not name the pods of ' + NS
    assert not entities(spec.get('ingressDeny'), 'fromEntities'), 'ingressDeny must name the outpost pods, not entities'
    expect_timeout(OUTPOST, 'drifter', PROBE)
    expect_answer(OUTPOST, 'drifter', api_server_url(), '-k')
if wants('cluster-allowed'):
    spec = lockdown_policy()
    assert entities(spec.get('ingress'), 'fromEntities') & {'cluster', 'all'}, 'The ingress allow rule must name the cluster entity'
    expect_status(NS, 'shuttle', PROBE, '200')
if wants('world-denied'):
    spec = lockdown_policy()
    denied = entities(spec.get('egressDeny'), 'toEntities')
    assert 'world' in denied and not denied & {'cluster', 'all', 'host', 'kube-apiserver'}, 'egressDeny must name the world entity only'
    assert entities(spec.get('egress'), 'toEntities') & {'cluster', 'all'}, 'The egress allow rule must keep traffic inside the cluster open'
    expect_timeout(NS, 'shuttle', WORLD)
    expect_status(NS, 'shuttle', PROBE, '200')
