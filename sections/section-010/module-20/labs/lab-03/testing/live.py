# Shared helpers for this lab's live checks. check.py runs this file in its own
# globals, so wants(), kubectl(), get() and command() are available here.
import json


def policies(namespace):
    return json.loads(kubectl('-n', namespace, 'get', 'networkpolicy', '-o', 'json'))['items']


def selector_matches(selector, labels):
    """Apply a Kubernetes label selector (matchLabels and matchExpressions)."""
    selector = selector or {}
    for key, value in (selector.get('matchLabels') or {}).items():
        if labels.get(key) != value:
            return False
    for expression in selector.get('matchExpressions') or []:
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


def selects_all(selector):
    """True for podSelector: {} (no matchLabels and no matchExpressions)."""
    selector = selector or {}
    return not selector.get('matchLabels') and not selector.get('matchExpressions')


def namespaces_matching(selector):
    items = json.loads(kubectl('get', 'namespace', '-o', 'json'))['items']
    return sorted(item['metadata']['name'] for item in items if selector_matches(selector, item['metadata'].get('labels') or {}))


def peer_namespaces(peer, policy_namespace):
    """The namespaces a peer reaches: only the policy namespace when it has no namespaceSelector."""
    if 'namespaceSelector' not in peer:
        return [policy_namespace]
    return namespaces_matching(peer['namespaceSelector'])


def port_set(rule):
    """The ports of a rule as an order-independent set of (protocol, port, endPort)."""
    return {(item.get('protocol', 'TCP'), str(item.get('port')), item.get('endPort')) for item in rule.get('ports') or []}


def peers_of(rule):
    return (rule.get('to') or []) + (rule.get('from') or [])


def targets(rule, labels, namespace):
    """True when every peer of the rule is a pod selector for these labels in this namespace only."""
    peers = peers_of(rule)
    return bool(peers) and all('ipBlock' not in peer and 'podSelector' in peer and selector_matches(peer['podSelector'], labels)
                               and peer_namespaces(peer, namespace) == [namespace] for peer in peers)


def app_ip(namespace, app):
    pods = json.loads(kubectl('-n', namespace, 'get', 'pods', '-l', 'app=' + app, '-o', 'json'))['items']
    addresses = [item['status'].get('podIP') for item in pods if item['status'].get('phase') == 'Running']
    assert addresses and all(addresses), f'The {app} pod in {namespace} must be running'
    return addresses[0]


def service_ip(namespace, name):
    return get('service', name, namespace)['spec']['clusterIP']


def curl(namespace, pod, url):
    """Run curl in a client pod with a three-second limit. Returns (exit code, HTTP status)."""
    result = command(['kubectl', '-n', namespace, 'exec', pod, '--', 'curl', '-s', '-o', '/dev/null', '-m', '3', '-w', '%{http_code}', url], success=False)
    return result.returncode, result.stdout.strip()


def expect_open(namespace, pod, url, note=''):
    code, status = curl(namespace, pod, url)
    assert code == 0 and status.startswith('2'), f'{namespace}/{pod} must get an HTTP 2xx answer from {url} {note}but curl exited {code} with status {status or "none"}'


def expect_blocked(namespace, pod, url, note=''):
    code, status = curl(namespace, pod, url)
    assert code == 28, f'{namespace}/{pod} must time out to {url} {note}but curl exited {code} with status {status or "none"}'


def resolves(namespace, pod, name='kubernetes.default.svc.cluster.local'):
    result = command(['kubectl', '-n', namespace, 'exec', pod, '--', 'timeout', '5', 'nslookup', name], success=False)
    return result.returncode == 0


def allows_dns(rules, protocol):
    """True when a rule allows this protocol on port 53 to the CoreDNS pods of kube-system and nothing wider."""
    for rule in rules:
        if (protocol, '53', None) not in port_set(rule):
            continue
        for peer in peers_of(rule):
            if 'ipBlock' in peer or 'namespaceSelector' not in peer:
                continue
            if namespaces_matching(peer['namespaceSelector']) != ['kube-system']:
                continue
            if 'podSelector' in peer and not selector_matches(peer['podSelector'], {'k8s-app': 'kube-dns'}):
                continue
            return True
    return False

NS, OUTPOST = 'starfleet-086-010-02-03', 'outpost-086-010-02-03'


def deny_policy():
    spec = get('networkpolicy', 'default-deny-all', NS)['spec']
    assert selects_all(spec.get('podSelector')), 'default-deny-all must select every pod with podSelector: {}'
    assert sorted(spec.get('policyTypes') or []) == ['Egress', 'Ingress'], 'default-deny-all must isolate ingress and egress'
    assert not spec.get('ingress') and not spec.get('egress'), 'default-deny-all must have no rules'


def shuttle_policy():
    spec = get('networkpolicy', 'shuttle-egress', NS)['spec']
    assert selector_matches(spec.get('podSelector'), {'app': 'shuttle'}), 'shuttle-egress must select the shuttle pod'
    for other in ('probe', 'ledger'):
        assert not selector_matches(spec.get('podSelector'), {'app': other}), 'shuttle-egress must select only the shuttle pod, not ' + other
    assert spec.get('policyTypes') == ['Egress'], 'shuttle-egress must cover egress only'
    return spec.get('egress') or []


def probe_policy():
    spec = get('networkpolicy', 'probe-ingress', NS)['spec']
    assert selector_matches(spec.get('podSelector'), {'app': 'probe'}), 'probe-ingress must select the probe pods'
    for other in ('shuttle', 'ledger'):
        assert not selector_matches(spec.get('podSelector'), {'app': other}), 'probe-ingress must select only the probe pods, not ' + other
    assert spec.get('policyTypes') == ['Ingress'], 'probe-ingress must cover ingress only'
    rules = spec.get('ingress') or []
    assert rules, 'probe-ingress needs an ingress rule'
    return rules


def is_dns(rule):
    return bool(rule.get('ports')) and all(str(item.get('port')) == '53' for item in rule['ports'])


if wants('default-deny-all'):
    deny_policy()
    expect_blocked(OUTPOST, 'drifter', 'http://%s:9898/healthz' % service_ip(NS, 'ledger'))
if wants('shuttle-reaches-probe'):
    rules = shuttle_policy()
    probe_policy()
    assert allows_dns(rules, 'UDP') and allows_dns(rules, 'TCP'), 'shuttle-egress must allow UDP and TCP 53 to kube-dns in kube-system only'
    expect_open(NS, 'shuttle', 'http://probe.%s:9898/healthz' % NS)
if wants('shuttle-blocked-from-ledger'):
    for rule in shuttle_policy():
        if is_dns(rule):
            continue
        assert port_set(rule) in ({('TCP', '9898', None)}, {('TCP', 'http', None)}), 'The probe rule must allow only TCP 9898'
        assert targets(rule, {'app': 'probe'}, NS), 'The probe rule must select the probe pods in ' + NS + ' only'
    expect_blocked(NS, 'shuttle', 'http://%s:9898/healthz' % service_ip(NS, 'ledger'))
if wants('auditor-reaches-probe-drifter-blocked'):
    for rule in probe_policy():
        assert port_set(rule) in ({('TCP', '9898', None)}, {('TCP', 'http', None)}), 'probe-ingress must allow only TCP 9898'
        for peer in peers_of(rule):
            assert 'ipBlock' not in peer, 'probe-ingress must not use ipBlock'
            if 'namespaceSelector' in peer:
                assert namespaces_matching(peer['namespaceSelector']) == [OUTPOST], 'The namespaceSelector must match only ' + OUTPOST
                assert selector_matches(peer.get('podSelector'), {'role': 'auditor'}) and not selector_matches(peer.get('podSelector'), {'app': 'drifter'}), 'The outpost peer must also select role=auditor in the same item'
    assert not policies(OUTPOST), 'Do not create policies in ' + OUTPOST
    probe = 'http://%s:9898/healthz' % service_ip(NS, 'probe')
    expect_open(OUTPOST, 'auditor', probe)
    expect_blocked(OUTPOST, 'drifter', probe)
