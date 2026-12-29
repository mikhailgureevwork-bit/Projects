[Portfolio](../../README.md) / Routing exercise

# WAN failover without a default-route leak

**Scenario.** A branch reaches a remote office over two WAN paths and has a separate internet uplink. If both office paths fail, traffic for that office should stop locally. The internet default route must remain available for other destinations.

```mermaid
flowchart LR
    B["Branch router"] -->|"Primary · AD 1"| A["WAN A"]
    B -->|"Backup · AD 200"| C["WAN B"]
    A --> R["Remote office · 198.51.100.0/24"]
    C --> R
    B -->|"Last resort for /24 · AD 250"| D["Discard"]
    B -->|"Default · 0.0.0.0/0"| E["Internet"]
```

## Two decisions

1. **Install routes.** For each identical prefix in [routes.csv](routes.csv), ignore paths marked unavailable and choose the lowest administrative distance (AD). The higher-distance backup is a floating static route in this model.
2. **Forward a packet.** Of the installed prefixes matching the destination, choose the longest prefix. The backup `/24` at distance 200 therefore beats the `/0` at distance 1 for the remote office.

[failover.py](failover.py) separates these operations into `install` and `lookup`. This lets a test change availability without rewriting routes.

```sh
python lab.py routing
```

| Simulated event | Office host 198.51.100.42 | Control host 203.0.113.5 |
|---|---|---|
| Both WANs available | WAN A | Internet |
| WAN A unavailable | WAN B | Internet |
| Both WANs unavailable | Discard | Internet |

[Full route decisions](../../RESULTS.md#wan-failover) include the matching prefix and distance.

## Failure analysis

Remove the `discard` row from a local copy of `routes.csv` and repeat the run. With both WAN paths down, the model now selects `internet` for the office host. The default route is still eligible. Restore the row and verify that only office traffic changes. [The dual outage test](../../tests/test_projects.py) runs the same comparison in memory.

**Operational check.** A physical interface can remain up while the far end is unreachable. Before depending on this design, verify how route withdrawal is triggered, whether a reachability check follows its intended WAN, and how the return path behaves. Compare routing and forwarding entries before, during and after a controlled failure.

**Scope.** This is an offline IPv4 model of already evaluated path health. It rejects tied distances and does not model equal-cost paths, recursive next hops, session recovery or convergence time. No configuration is sent to the C891.

**References** · [Cisco on route selection and administrative distance](https://www.cisco.com/c/en/us/support/docs/ip/border-gateway-protocol-bgp/15986-admin-distance.html) · [RFC 5737 documentation addresses](https://www.rfc-editor.org/rfc/rfc5737.html)
