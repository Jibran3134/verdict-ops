from pathlib import Path

import yaml


def test_model_discovery_has_a_bidirectional_internal_tool_path():
    policies = list(yaml.safe_load_all(Path('k8s/network-policies.yaml').read_text()))
    outbound = [p for p in policies if p['spec']['podSelector'].get('matchLabels', {}).get('app') == 'ideation']
    inbound = [p for p in policies if p['spec']['podSelector'].get('matchLabels', {}).get('app') == 'tools']
    assert any(peer.get('podSelector', {}).get('matchLabels', {}).get('app') == 'tools'
               for p in outbound for rule in p['spec'].get('egress', []) for peer in rule.get('to', []))
    assert any(peer.get('podSelector', {}).get('matchLabels', {}).get('app') == 'ideation'
               and any(port.get('port') == 8000 and port.get('protocol') == 'TCP'
                       for port in rule.get('ports', []))
               for p in inbound for rule in p['spec'].get('ingress', []) for peer in rule.get('from', []))


def test_public_egress_stays_exclusive_to_the_tool_layer():
    policies = list(yaml.safe_load_all(Path('k8s/network-policies.yaml').read_text()))
    public = [p for p in policies for rule in p['spec'].get('egress', [])
              if any(peer.get('ipBlock', {}).get('cidr') == '0.0.0.0/0' for peer in rule.get('to', []))]
    assert public
    assert all(p['spec']['podSelector'] == {'matchLabels': {'app': 'tools'}} for p in public)
