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


def agent_on(node):
    """The Cilium agent pod that runs on a node."""
    pods = json.loads(kubectl('-n', 'kube-system', 'get', 'pods', '-l', 'k8s-app=cilium', '--field-selector', 'spec.nodeName=' + node, '-o', 'json'))['items']
    assert pods, 'No Cilium agent runs on node ' + node
    return pods[0]['metadata']['name']


def agent_exec(node, *args):
    result = command(['kubectl', '-n', 'kube-system', 'exec', agent_on(node), '-c', 'cilium-agent', '--', *args], success=False)
    assert result.returncode == 0, f'{args[0]} failed in the Cilium agent on {node}: ' + (result.stderr.strip().splitlines() or ['no output'])[-1]
    return result.stdout

NS, OUTPOST = 'starfleet-086-010-04-04', 'outpost-086-010-04-04'
PROBE = f'http://probe.{NS}:9898/healthz'


def probe_endpoint():
    """The probe pod, its node and its Cilium endpoint id."""
    pod = running_pod(NS, 'app=probe')
    name = pod['metadata']['name']
    endpoint = (get('ciliumendpoint', name, NS).get('status') or {}).get('id')
    assert endpoint, 'The probe pod has no Cilium endpoint id yet'
    return name, pod['spec']['nodeName'], str(endpoint)


def audit_enabled():
    name, node, endpoint = probe_endpoint()
    mode = agent_exec(node, 'cilium-dbg', 'endpoint', 'get', endpoint, '-o', 'jsonpath={[*].spec.options.PolicyAuditMode}').strip()
    assert mode == 'Enabled', f'Policy audit mode is not enabled on the endpoint of {name}'
    data = get('configmap', 'cilium-config', 'kube-system').get('data') or {}
    assert data.get('policy-audit-mode', 'false') != 'true', 'Enable audit mode on the probe endpoint only, not for the whole agent'
    return node


def ingress_policy():
    spec = get('ciliumnetworkpolicy', 'probe-ingress', NS)['spec']
    probe = running_pod(NS, 'app=probe')['metadata']['name']
    assert selector_matches(spec.get('endpointSelector'), pod_labels(NS, probe), NS), 'probe-ingress must select the probe pods'
    rules = spec.get('ingress') or []
    assert rules, 'probe-ingress needs an ingress rule'
    for rule in rules:
        peers = rule.get('fromEndpoints') or []
        assert peers and set(rule) <= {'fromEndpoints', 'toPorts'}, 'Admit the client with fromEndpoints only'
        for peer in peers:
            assert selector_matches(peer, pod_labels(NS, 'shuttle'), NS), 'fromEndpoints must select the shuttle pod'
            assert not selector_matches(peer, pod_labels(OUTPOST, 'drifter'), NS), 'fromEndpoints must not select drifter'
        assert [ports_of(entry) for entry in rule.get('toPorts') or []] == [[('9898', 'TCP')]], 'The rule must allow TCP 9898 only'
    names = [item['metadata']['name'] for item in json.loads(kubectl('get', 'networkpolicy,ciliumnetworkpolicy', '-A', '-o', 'json'))['items']]
    assert names == ['probe-ingress'], 'Create only the probe-ingress policy'


if wants('audit-enabled'):
    audit_enabled()
if wants('policy-created'):
    audit_enabled()
    ingress_policy()
    expect_status(NS, 'shuttle', PROBE, '200')
if wants('drifter-audited'):
    node = audit_enabled()
    ingress_policy()
    expect_status(OUTPOST, 'drifter', PROBE, '200')
    flows = agent_exec(node, 'hubble', 'observe', '--verdict', 'AUDIT', '--from-pod', OUTPOST + '/drifter', '-o', 'json', '--last', '1')
    assert flows.strip(), 'Hubble shows no AUDIT verdict for drifter yet: the policy would drop it, so audit mode must report it'
