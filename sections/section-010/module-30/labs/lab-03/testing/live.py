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

NS = 'starfleet-086-010-03-03'
PROBE_NAME = f'probe.{NS}.svc.cluster.local'


def api_server():
    """The API server address and port behind the kubernetes Service, taken from its EndpointSlice."""
    slices = json.loads(kubectl('-n', 'default', 'get', 'endpointslices', '-l', 'kubernetes.io/service-name=kubernetes', '-o', 'json'))['items']
    assert slices and slices[0].get('endpoints'), 'The kubernetes Service has no endpoints'
    return slices[0]['endpoints'][0]['addresses'][0], slices[0]['ports'][0]['port']


def egress_policy():
    spec = get('ciliumnetworkpolicy', 'shuttle-egress', NS)['spec']
    assert selector_matches(spec.get('endpointSelector'), pod_labels(NS, 'shuttle'), NS), 'The shuttle-egress policy must select the shuttle pod'
    probe = running_pod(NS, 'app=probe')['metadata']['name']
    assert not selector_matches(spec.get('endpointSelector'), pod_labels(NS, probe), NS), 'The shuttle-egress policy must select only the shuttle pod'
    rules = spec.get('egress') or []
    assert rules, 'The policy needs egress rules'
    return rules


def rules_with_entity(rules, entity):
    return [rule for rule in rules if entity in (rule.get('toEntities') or [])]


if wants('dns-proxy-rule'):
    rules = egress_policy()
    dns = running_pod('kube-system', 'k8s-app=kube-dns')['metadata']['name']
    dns_rules = [rule for rule in rules if any(selector_matches(peer, pod_labels('kube-system', dns), NS) for peer in rule.get('toEndpoints') or [])]
    assert dns_rules, 'An egress rule must select the CoreDNS pods (k8s-app=kube-dns in kube-system) with toEndpoints'
    entries = [entry for rule in dns_rules for entry in rule.get('toPorts') or []]
    assert any(('53', 'ANY') in ports_of(entry) or ('53', 'UDP') in ports_of(entry) for entry in entries), 'The DNS rule must allow port 53'
    assert all((entry.get('rules') or {}).get('dns') for entry in entries), 'The DNS rule needs rules.dns so the Cilium DNS proxy reads the answers'
    service_ip = get('service', 'probe', NS)['spec']['clusterIP']
    result = command(['kubectl', '-n', NS, 'exec', 'shuttle', '--', 'nslookup', PROBE_NAME], success=False)
    assert result.returncode == 0 and service_ip in result.stdout, 'shuttle must resolve ' + PROBE_NAME
if wants('fqdn-learned'):
    rules = egress_policy()
    fqdn_rules = [rule for rule in rules if rule.get('toFQDNs')]
    assert fqdn_rules, 'An egress rule needs toFQDNs'
    for rule in fqdn_rules:
        assert [item.get('matchName') for item in rule['toFQDNs']] == ['example.com'], 'toFQDNs must name only example.com with matchName'
        assert [ports_of(entry) for entry in rule.get('toPorts') or []] == [[('443', 'TCP')]], 'The toFQDNs rule must allow only TCP 443'
    curl(NS, 'shuttle', 'https://example.com/')
    node = get('pod', 'shuttle', NS)['spec']['nodeName']
    assert 'example.com' in agent_exec(node, 'cilium-dbg', 'fqdn', 'cache', 'list'), 'The Cilium DNS proxy has not learned example.com: check the DNS rule'
if wants('apiserver-allowed'):
    rules = egress_policy()
    assert rules_with_entity(rules, 'kube-apiserver'), 'An egress rule must allow the kube-apiserver entity'
    address, port = api_server()
    expect_answer(NS, 'shuttle', f'https://{address}:{port}/version', '-k')
if wants('host-allowed'):
    rules = egress_policy()
    host_rules = rules_with_entity(rules, 'host')
    assert host_rules and all([ports_of(entry) for entry in rule.get('toPorts') or []] == [[('10250', 'TCP')]] for rule in host_rules), 'The host entity rule must allow only TCP 10250'
    host_ip = get('pod', 'shuttle', NS)['status']['hostIP']
    expect_answer(NS, 'shuttle', f'https://{host_ip}:10250/healthz', '-k')
if wants('probe-blocked'):
    rules = egress_policy()
    for rule in rules:
        assert not set(rule.get('toEntities') or []) & {'world', 'cluster', 'all', 'remote-node'}, 'Do not allow the world, cluster, remote-node or all entities'
        assert not rule.get('toCIDR') and not rule.get('toCIDRSet'), 'Do not allow address ranges'
    names = [item['metadata']['name'] for item in json.loads(kubectl('-n', NS, 'get', 'networkpolicy,ciliumnetworkpolicy', '-o', 'json'))['items']]
    assert names == ['shuttle-egress'], 'Create only the shuttle-egress policy in ' + NS
    expect_timeout(NS, 'shuttle', f'http://{PROBE_NAME}:9898/healthz')
