[Portfolio](../../README.md) / Home lab 02

# Troubleshooting a lab VLAN on the Cisco C891

I use a Cisco C891 for routing and switching, with separate zones for my everyday devices, lab machines, DMZ and outside connection. When I moved my Raspberry Pi monitoring host onto the lab VLAN, I could reach it over SSH until I rebooted it. A DHCP lease was still present.

## Why the first successful ping was misleading

The router reached the Pi on **five out of five** attempts. The source interface was on the same subnet as the Pi. Replies to my workstation on another VLAN needed a route back. I checked what the Pi learned from DHCP before changing any firewall rules.

```mermaid
flowchart LR
    W["Personal workstation"] -->|"Management traffic"| C["Cisco C891"]
    C -->|"Lab VLAN"| P["Raspberry Pi"]
    C -->|"Separate zone"| D["DMZ"]
    C -->|"Translation and inspection"| O["Outside"]
```

This is a simplified diagram of the physical lab. Internal addresses, exact interface mappings and access lists are omitted.

## Troubleshooting record

| Step | Evidence | Interpretation and next action |
|---|---|---|
| Verify local reachability | The DHCP binding existed and the C891 received all five replies. | The Pi was reachable from its own subnet. Verify its return route to the workstation. |
| Review DHCP | The lab pool supplied DNS but omitted the default gateway. | Supply the gateway through DHCP and confirm the Pi learns a default route after renewal or reboot. |
| Retest | The Pi then showed a default route. External pings still failed. | Check the router path separately. A DNS change cannot explain failure by numeric address alone. |
| Compare security policies | The lab-to-outside zone pair had an inspection policy covering TCP, UDP and ICMP. | An outbound policy existed. Review translation and counters before relaxing any firewall rule. |
| Review NAT | The lab interface lacked the inside NAT role. The translation access list matched only the everyday network. | Two changes were indicated for this design. Include the lab subnet in the NAT match and classify its routed interface as inside. |

**Outcome.** The Pi subsequently returned router interface counters through the SNMP exporter, and [all three Prometheus jobs showed UP](../monitoring/README.md). Those local checks establish monitoring connectivity. A repeat external test and a matching translation entry would be needed to confirm the full outbound path.

## Verification plan for the next change

- On the Pi, use `ip route` after reboot. Confirm a persistent default route and the expected connected network.
- On the router, compare `show ip dhcp binding`, `show zone-pair security` and `show ip nat statistics` with the intended design. Keep the output private.
- Generate an authorised application request from the lab. Check the translation entry and the relevant firewall session. Verify name resolution separately.
- Confirm that a permitted management session still works and that an unsolicited reverse connection is blocked. Record the observed rule or session, then remove any temporary exception.

A NAT access list selects traffic for translation. The zone policy controls inspected flows between zones. Reviewing those functions separately kept the diagnosis focused.

**References** · [DHCP router option](https://www.rfc-editor.org/rfc/rfc2132.html#section-3.5) · [Cisco zone policies](https://www.cisco.com/en/US/docs/ios-xml/ios/sec_data_zbf/configuration/15-1s/sec-zone-pol-fw.html) · [Cisco NAT](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/ipaddr_nat/configuration/15-sy/nat-15-sy-book.pdf)

## A proposed policy that can be tested offline

This example describes **new connections** between fictional roles. The arrows show proposed decisions, independent of where rules are enforced. The table contains no exported device configuration.

```mermaid
flowchart LR
    M["Monitoring host"] -->|"Allow TCP 9100"| L["Lab machines"]
    O["Outside"] -.->|"Deny new connections"| L
    L -.->|"Deny"| P["Personal computer"]
    P -->|"Allow SSH only"| L
    P -->|"DNS"| R["Resolver"]
    L -->|"DNS"| R
```

[policy.csv](policy.csv) holds the rules. [checks.csv](checks.csv) holds separate expectations. [check.py](check.py) evaluates each new flow against the rules from top to bottom. The first matching rule wins. A `*` matches any value in a rule. The default action is deny.

| Policy decision | Reason | Example that should fail to connect |
|---|---|---|
| Monitoring host may reach lab TCP 9100. | Limit the exception to one service and direction. | Same host to lab TCP 22. |
| Lab and personal hosts can send DNS queries to the resolver on UDP and TCP 53. | DNS uses both transports. | Lab to resolver TCP 443. |
| Allow SSH from the designated personal workstation to the lab. Deny new sessions from the lab to the personal machine. | Retain a management path while limiting access from experimental hosts. | Lab to personal TCP 445. |
| Deny remaining traffic. | Catch unexpected sources and services. | Outside to lab TCP 9100. |

## Run and challenge the policy

```sh
python homelab/firewalls/check.py
```

All [15 test flows](../../RESULTS.md#firewall-policy) should return `PASS`. The command exits with status 1 if an actual decision differs from the expectation. A successful deny test means the policy blocked that flow.

**Change exercise.** In a local copy of `policy.csv`, insert the following line immediately below the header.

```csv
X01,lab,*,*,*,allow
```

Run the check again. Traffic from lab to personal TCP 445 now matches `X01` before the later deny. The test should flag the rule ID and the unexpected allow. Remove the inserted line, rerun and verify that the failures clear.

## What to verify on real equipment

1. Establish which device or host enforces the rule. Confirm the source, destination, protocol and direction.
2. Compare the intended route with the return path. Check whether address translation changes the addresses seen by the firewall.
3. Use a permitted application request and one expected denial in an authorised lab. Compare timestamps with the relevant rule counters or logs. A timeout alone cannot identify the cause.
4. Save the previous policy privately before a change and retain an independent way to restore access. Revert any change that breaks a required service and repeat both checks.

The model does not simulate connection tracking, return traffic, NAT, VLANs or the Cisco IOS command syntax. A passing report only validates the listed examples against this table. The separate [Prometheus demonstration](../monitoring/DEMO.md) runs locally on port 9710 and requires no network firewall exception.

**Reference** · [RFC 7766 on TCP support in DNS](https://www.rfc-editor.org/rfc/rfc7766.html)
