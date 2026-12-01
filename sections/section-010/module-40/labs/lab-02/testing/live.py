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

NS, OUTPOST = 'starfleet-086-010-04-02', 'outpost-086-010-04-02'
PROBE = f'http://probe.{NS}:9898/healthz'


def findings():
    """The hubble-findings ConfigMap the learner writes."""
    data = get('configmap', 'hubble-findings', NS).get('data') or {}
    assert data, 'The hubble-findings ConfigMap has no data'
    return data


def field(item, snake):
    """Hubble JSON uses snake_case; protojson tools may write camelCase."""
    parts = snake.split('_')
    camel = parts[0] + ''.join(part.title() for part in parts[1:])
    return item.get(snake, item.get(camel)) if isinstance(item, dict) else None


def first_flow(text):
    for line in text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict) and isinstance(item.get('flow'), dict):
            item = item['flow']
        if isinstance(item, dict):
            return item
    raise AssertionError('drop-flow must hold one flow from hubble observe -o json')


def policy_peers():
    spec = get('ciliumnetworkpolicy', 'probe-ingress', NS)['spec']
    probe = running_pod(NS, 'app=probe')['metadata']['name']
    assert selector_matches(spec.get('endpointSelector'), pod_labels(NS, probe), NS), 'probe-ingress must still select the probe pods'
    return spec


if wants('dropped-source'):
    value = (findings().get('dropped-source') or '').strip()
    assert value == 'tug', 'dropped-source must name the client pod whose requests are dropped'
if wants('drop-flow-json'):
    flow = first_flow(findings().get('drop-flow') or '')
    assert str(field(flow, 'verdict')) in ('DROPPED', '2'), 'The flow in drop-flow must have the verdict DROPPED'
    event_type = field(flow, 'event_type') or {}
    assert event_type.get('type') in (1, 5), 'The flow in drop-flow must be a drop or policy verdict event'
    source, destination = field(flow, 'source') or {}, field(flow, 'destination') or {}
    assert field(source, 'pod_name') == 'tug' and field(source, 'namespace') == NS, 'The flow in drop-flow must come from the tug pod'
    assert str(field(destination, 'pod_name') or '').startswith('probe-') and field(destination, 'namespace') == NS, 'The flow in drop-flow must go to a probe pod'
if wants('tug-allowed'):
    findings()
    spec = policy_peers()
    for rule in spec.get('ingress') or []:
        assert not rule.get('fromEntities') and not rule.get('fromCIDR') and not rule.get('fromCIDRSet'), 'Allow the client pods by label only'
    names = [item['metadata']['name'] for item in json.loads(kubectl('get', 'networkpolicy,ciliumnetworkpolicy', '-A', '-o', 'json'))['items']]
    assert names == ['probe-ingress'], 'Keep probe-ingress as the only policy'
    expect_status(NS, 'tug', PROBE, '200')
    expect_status(NS, 'shuttle', PROBE, '200')
    expect_timeout(OUTPOST, 'drifter', PROBE)
