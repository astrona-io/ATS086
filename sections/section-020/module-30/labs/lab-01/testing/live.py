# Shared helpers for this lab's live checks. check.py runs this file in its own
# globals, so wants(), kubectl(), get(), command() and node_exec() are available.
import hashlib
import json
import re

SYSTEM = 'kube-system'


def cilium_config():
    return get('configmap', 'cilium-config', SYSTEM).get('data') or {}


def helm_values():
    """The user-supplied values of the Helm release cilium."""
    result = command(['helm', '--namespace', SYSTEM, 'get', 'values', 'cilium', '--output', 'json'], success=False)
    assert result.returncode == 0, 'Cannot read the values of the Helm release cilium in kube-system'
    return json.loads(result.stdout or 'null') or {}


def value(values, path):
    for key in path.split('.'):
        if not isinstance(values, dict) or key not in values:
            return None
        values = values[key]
    return values


def is_true(item):
    return str(item).lower() == 'true'


def node_names():
    return sorted(item['metadata']['name'] for item in json.loads(kubectl('get', 'nodes', '-o', 'json'))['items'])


def control_plane_nodes():
    items = json.loads(kubectl('get', 'nodes', '-l', 'node-role.kubernetes.io/control-plane', '-o', 'json'))['items']
    return {item['metadata']['name'] for item in items}


def agents():
    """Map every node to its ready Cilium agent pod."""
    pods = json.loads(kubectl('-n', SYSTEM, 'get', 'pods', '-l', 'k8s-app=cilium', '-o', 'json'))['items']
    found = {}
    for pod in pods:
        if pod['metadata'].get('deletionTimestamp'):
            continue
        name = pod['metadata']['name']
        ready = any(item['type'] == 'Ready' and item['status'] == 'True' for item in pod['status'].get('conditions', []))
        assert ready, 'Cilium agent ' + name + ' is not ready; wait for the DaemonSet rollout'
        found[pod['spec']['nodeName']] = name
    assert sorted(found) == node_names(), 'Every node needs one ready Cilium agent; wait for the DaemonSet rollout'
    return found


def agent_run(pod, *args):
    result = command(['kubectl', '-n', SYSTEM, 'exec', pod, '-c', 'cilium-agent', '--', *args], success=False)
    assert result.returncode == 0, f'{args[0]} failed in {pod}: ' + (result.stderr.strip().splitlines() or ['no output'])[-1]
    return result.stdout


def encrypt_status(pod):
    """Parse `cilium-dbg encrypt status`: mode, interface, public key, peers and IPsec keys."""
    text = agent_run(pod, 'cilium-dbg', 'encrypt', 'status')
    patterns = {
        'mode': r'^Encryption:\s*(\S+)',
        'interface': r'^Interface:\s*(\S+)',
        'public_key': r'Public key:\s*(\S+)',
        'peers': r'Number of peers:\s*(\d+)',
        'keys': r'^Keys in use:\s*(\d+)',
    }
    found = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.M)
        found[key] = match.group(1) if match else None
    return found


def status_line(pod):
    for line in agent_run(pod, 'cilium-dbg', 'status').splitlines():
        if line.startswith('Encryption:'):
            return line
    raise AssertionError('cilium-dbg status in ' + pod + ' has no Encryption line')


def runtime(pod):
    """The configuration the running agent loaded at start (cilium-dbg config -r)."""
    return json.loads(agent_run(pod, 'cilium-dbg', 'config', '-r', '-o', 'json'))


def expect_wireguard_agents():
    peers = str(len(node_names()) - 1)
    for node, pod in agents().items():
        status = encrypt_status(pod)
        assert status['mode'] == 'Wireguard', f'The agent on {node} reports encryption {status["mode"]}, not Wireguard'
        assert status['interface'] == 'cilium_wg0', f'The agent on {node} has no cilium_wg0 interface'
        assert status['peers'] == peers, f'The agent on {node} has {status["peers"]} WireGuard peers, expected {peers}'


def expect_public_keys():
    for node, pod in agents().items():
        reported = encrypt_status(pod)['public_key']
        assert reported, f'The agent on {node} reports no WireGuard public key'
        published = (get('ciliumnode', node, None)['metadata'].get('annotations') or {}).get('network.cilium.io/wg-pub-key')
        assert published == reported, f'CiliumNode {node} must publish the public key that its agent reports'


def pod_node(name):
    node = get('pod', name)['spec'].get('nodeName')
    assert node, 'Pod ' + name + ' is not scheduled'
    return node


def probe_node():
    pods = json.loads(kubectl('-n', NAMESPACE, 'get', 'pods', '-l', 'app=probe', '-o', 'json'))['items']
    nodes = {item['spec'].get('nodeName') for item in pods if item['status'].get('phase') == 'Running'}
    assert len(nodes) == 1 and None not in nodes, 'The probe pod must be running'
    return nodes.pop()


def http_code():
    result = command(['kubectl', '-n', NAMESPACE, 'exec', 'shuttle', '--', 'curl', '-s', '-m', '5', '-o', '/dev/null',
                      '-w', '%{http_code}', f'http://probe.{NAMESPACE}:9898/healthz'], success=False)
    return result.stdout.strip() or 'no answer'


def expect_http_ok():
    code = http_code()
    assert code == '200', 'shuttle must receive HTTP 200 from probe, but got: ' + code


def wireguard_bytes(node):
    result = node_exec(node, 'cat', '/sys/class/net/cilium_wg0/statistics/rx_bytes', success=False)
    assert result.returncode == 0, f'Node {node} has no cilium_wg0 interface'
    return int(result.stdout.strip())


def expect_traffic_through_wireguard():
    """shuttle reaches probe on the other node, and the bytes arrive through cilium_wg0 there."""
    target = probe_node()
    assert pod_node('shuttle') != target, 'shuttle and probe must run on different nodes; do not move the workloads'
    before = wireguard_bytes(target)
    for _ in range(3):
        expect_http_ok()
    after = wireguard_bytes(target)
    assert after > before, f'The requests from shuttle did not arrive through cilium_wg0 on {target}'


def ipsec_key_line():
    secret = command(['kubectl', '-n', SYSTEM, 'get', 'secret', 'cilium-ipsec-keys', '-o', 'json'], success=False)
    assert secret.returncode == 0, 'Create the Secret cilium-ipsec-keys in kube-system'
    data = json.loads(secret.stdout).get('data') or {}
    assert list(data) == ['keys'], 'The Secret cilium-ipsec-keys must hold exactly one key, named keys'
    import base64
    return base64.b64decode(data['keys']).decode().strip()


KEY_FORMAT = r'(\d+)(\+?) (\S+) ([0-9a-fA-F]+) (\d+)'


def parse_key(line):
    match = re.fullmatch(KEY_FORMAT, line)
    assert match, 'The key line must read: <key-id>+ rfc4106(gcm(aes)) <hex key> 128'
    key_id, plus, algorithm, material, size = match.groups()
    assert plus == '+', 'Add a plus sign after the key ID, so every tunnel gets its own key'
    assert algorithm == 'rfc4106(gcm(aes))' and size == '128', 'Use the algorithm rfc4106(gcm(aes)) with key size 128'
    assert len(material) == 40, 'The key material must be 20 random bytes, written as 40 hexadecimal characters'
    assert 1 <= int(key_id) <= 15, 'The key ID must be between 1 and 15'
    return int(key_id), material.lower()


def xfrm_spis(node):
    result = node_exec(node, 'ip', 'xfrm', 'state', success=False)
    assert result.returncode == 0, 'Cannot read the IPsec states on ' + node
    return {int(item, 16) for item in re.findall(r'proto esp spi 0x([0-9a-f]+)', result.stdout)}


def expect_ipsec_agents():
    for node, pod in agents().items():
        status = encrypt_status(pod)
        assert status['mode'] == 'IPsec', f'The agent on {node} reports encryption {status["mode"]}, not IPsec'
        assert status['keys'] and int(status['keys']) >= 1, f'The agent on {node} has no IPsec key in use'


def expect_spi_on_nodes(key_id):
    for node in node_names():
        assert key_id in xfrm_spis(node), f'Node {node} has no IPsec state with SPI {key_id}; the agents have not installed key {key_id} yet'



def expect_strict_runtime():
    for node, pod in agents().items():
        loaded = runtime(pod)
        assert loaded.get('EnableEncryptionStrictModeEgress') is True, f'The agent on {node} did not load strict egress mode; restart the agents'
        assert loaded.get('EncryptionStrictEgressCIDR') == '10.244.0.0/16', f'The agent on {node} uses the strict mode CIDR {loaded.get("EncryptionStrictEgressCIDR")}, expected 10.244.0.0/16'
        assert loaded.get('EncryptionStrictEgressAllowRemoteNodeIdentities') is True, f'The agent on {node} does not allow remote node identities; this cluster uses tunnel mode'


if wants('wireguard-agents'):
    expect_wireguard_agents()
if wants('strict-egress-config'):
    values = helm_values()
    assert is_true(value(values, 'encryption.enabled')) and value(values, 'encryption.type') == 'wireguard', 'Enable encryption with encryption.type=wireguard'
    assert is_true(value(values, 'encryption.strictMode.egress.enabled')), 'Set encryption.strictMode.egress.enabled=true'
    assert value(values, 'encryption.strictMode.egress.cidr') == '10.244.0.0/16', 'Set encryption.strictMode.egress.cidr=10.244.0.0/16'
    assert is_true(value(values, 'encryption.strictMode.egress.allowRemoteNodeIdentities')), 'Set encryption.strictMode.egress.allowRemoteNodeIdentities=true'
    data = cilium_config()
    assert data.get('enable-encryption-strict-mode-egress') == 'true', 'cilium-config must have enable-encryption-strict-mode-egress set to true'
    assert data.get('encryption-strict-egress-cidr') == '10.244.0.0/16', 'cilium-config must have encryption-strict-egress-cidr set to 10.244.0.0/16'
    assert data.get('encryption-strict-egress-allow-remote-node-identities') == 'true', 'cilium-config must allow remote node identities'
if wants('agents-strict'):
    expect_strict_runtime()
if wants('traffic-kept'):
    expect_strict_runtime()
    expect_wireguard_agents()
    expect_traffic_through_wireguard()
