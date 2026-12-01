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

NS, OUTPOST = 'starfleet-086-010-04-03', 'outpost-086-010-04-03'
PROBE = f'http://probe.{NS}:9898/healthz'


def enforcement_default():
    """The setting and every agent must use the default enforcement mode."""
    data = get('configmap', 'cilium-config', 'kube-system').get('data') or {}
    assert data.get('enable-policy') == 'default', 'cilium-config must set enable-policy to default'
    daemonset = get('daemonset', 'cilium', 'kube-system')
    status = daemonset.get('status') or {}
    assert status.get('observedGeneration') == daemonset['metadata'].get('generation') and status.get('updatedNumberScheduled') == status.get('desiredNumberScheduled') == status.get('numberReady'), 'Restart the Cilium agents so they read the new setting'
    # kubectl hides managedFields unless asked; their times show when the ConfigMap last changed.
    config = json.loads(kubectl('-n', 'kube-system', 'get', 'configmap', 'cilium-config', '--show-managed-fields', '-o', 'json'))
    changed = max([entry.get('time', '') for entry in config['metadata'].get('managedFields') or []] + [config['metadata']['creationTimestamp']])
    agents = json.loads(kubectl('-n', 'kube-system', 'get', 'pods', '-l', 'k8s-app=cilium', '-o', 'json'))['items']
    assert agents, 'No Cilium agent pods found'
    for agent in agents:
        assert agent['metadata']['creationTimestamp'] >= changed, 'Restart the Cilium agents after changing cilium-config: ' + agent['metadata']['name'] + ' is older than the change'
        assert all(item.get('ready') for item in agent['status'].get('containerStatuses') or []), agent['metadata']['name'] + ' is not ready yet'


if wants('enforcement-default'):
    enforcement_default()
if wants('drifter-dropped'):
    enforcement_default()
    expect_timeout(OUTPOST, 'drifter', PROBE)
if wants('shuttle-allowed'):
    enforcement_default()
    expect_status(NS, 'shuttle', PROBE, '200')
if wants('policy-unchanged'):
    enforcement_default()
    spec = get('ciliumnetworkpolicy', 'probe-from-shuttle', NS)['spec']
    assert spec.get('endpointSelector') == {'matchLabels': {'app': 'probe'}}, 'Do not change the endpointSelector of probe-from-shuttle'
    rules = spec.get('ingress') or []
    assert len(rules) == 1 and rules[0].get('fromEndpoints') == [{'matchLabels': {'app': 'shuttle'}}], 'Do not change the rules of probe-from-shuttle'
    names = [item['metadata']['name'] for item in json.loads(kubectl('get', 'networkpolicy,ciliumnetworkpolicy', '-A', '-o', 'json'))['items']]
    assert names == ['probe-from-shuttle'], 'Do not add policies: fix the enforcement mode'
    assert not json.loads(kubectl('get', 'ciliumclusterwidenetworkpolicy', '-o', 'json'))['items'], 'Do not add a clusterwide policy'
