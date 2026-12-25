# Defensive security architecture

This document describes who is responsible for which protection. It contains no attack method, no weakness analysis of a real system
and no key handling procedure.

## Two questions that must stay separate

| | Safety | Security |
|---|---|---|
| Question | Can a random or systematic fault cause harm? | Can a person cause harm on purpose? |
| Typical means | Safety code, sequence and time checks, safe reaction | Authentication, encryption, access control, updates |
| Reaction to doubt | Go to a safe state, usually by stopping | Block, alarm, keep the service running if possible |
| Rate of change | Slow, each change needs a safety case | Fast, algorithms age |

A safety code detects corruption and a wrong sender, so the system can react safely. It does not provide confidentiality or
availability (PDA-SEC-020). The table is explanatory.

The newest baseline draws the line in the architecture: SUBSET-146 places security in a layer of its own **so that it can be updated
without re-approving the safety rating** (PDA-SEC-012).

## What protects what

```mermaid
flowchart LR
    subgraph T["Train"]
        A["ETCS on-board"]
        M["Mobile station"]
    end
    B["Base station"]
    S["SGSN"]
    N["Core and fixed network"]
    R["RBC"]
    A --- M --- B --- S --- N --- R
    M <-->|"1 radio ciphering, circuit mode"| B
    M <-->|"2 LLC ciphering, packet mode"| S
    A <-->|"3 EuroRadio safety code"| R
    A <-->|"4 TLS, over FRMCS"| R
```

The figure overlays circuit mode, packet mode and FRMCS to compare spans. They are not all active together.

| # | Mechanism | Span | Gives | Does not give | Evidence |
|---|---|---|---|---|---|
| 1 | GSM radio ciphering | Mobile to base station | Privacy on the air | End-to-end confidentiality | PDA-SEC-001 |
| 2 | Packet ciphering | Mobile to SGSN | Privacy over a longer span | End-to-end confidentiality | PDA-SEC-008 |
| 3 | EuroRadio | On-board to trackside safety layer | Peer authentication at set-up, origin of each message | Confidentiality | PDA-SEC-010 |
| 4 | TLS (SUBSET-146) | End to end | Mutual authentication, protection against modification | Mandatory confidentiality for train control messages | PDA-SEC-013, PDA-SEC-014 |

The application annex of SUBSET-146 covers on-line key management, ATO, and ETCS over FRMCS (PDA-SEC-024). ETCS over GSM-R is not in
the list.

## Authentication responsibilities

| Who proves identity to whom | Mechanism | Responsible |
|---|---|---|
| SIM to network | GSM authentication (PDA-SEC-002, PDA-SEC-021) | Mobile operator |
| Network to SIM | Not provided by GSM authentication (PDA-SEC-003) | – |
| ETCS on-board and RBC, mutually | EuroRadio set-up (PDA-SEC-010) | ETCS operators, through the KMC |
| FRMCS end points, mutually | TLS (PDA-SEC-014) | Operators of the certificate infrastructure |
| Person to role | Functional number registration, operating rules | Railway |

The last row is easy to overlook. A functional number states a role; the evidence behind it is the subscription and the operating
rules, not a proof of the person. It fits that Follow Me, with its reduced security requirements, must not be offered in standard public operation (PDA-NUM-002).

## Trust boundaries

```mermaid
flowchart TB
    subgraph Z1["Safety domain"]
        E1["ETCS on-board"]
        E2["RBC"]
    end
    subgraph Z2["Railway communication domain"]
        N1["Radio network"]
        N2["Dispatcher system"]
    end
    subgraph Z3["Outside"]
        P["Public networks, other operators, suppliers"]
    end
    subgraph Z4["Key and certificate domain"]
        K["KMC, certificate authority"]
    end
    E1 <-->|"A"| N1
    N1 <-->|"A"| E2
    N1 <-->|"B"| P
    N2 <--> N1
    K -->|"C"| E1
    K -->|"C"| E2
```

| Boundary | Assumption | Consequence |
|---|---|---|
| A: safety to communication | The network is not trusted for safety (PDA-ETC-003) | End-to-end checks in EuroRadio |
| B: railway to outside | EIRENE says its network is not fully private (PDA-NUM-012) | Controls at interconnections; closed user groups are one option (PDA-SEC-022) |
| C: key management to equipment | The KMC is trusted | Protecting it has the highest priority |

The railway voice services have no equivalent of boundary A. Voice relies on the network and on operating rules, such as repeating
safety-critical instructions.

## Key management responsibilities

Three key families with three owners (PDA-SEC-018):

| Family | Protects | Owner | Defined in |
|---|---|---|---|
| SIM keys | Access to the mobile network | Mobile operator; each railway may use its own algorithm (PDA-SEC-007) | GSM security specifications |
| EuroRadio keys | Origin and integrity of ETCS messages | KMC of the domain (PDA-SEC-015) | SUBSET-037-2, 038, 114, 137 |
| TLS credentials | Transport security | Certificate authority | SUBSET-137, SUBSET-146 |

- A key management domain is one KMC with everything that uses it, and each entity refers to only one KMC (PDA-SEC-016).
- Exchange **between** KMCs has its own specification, limited to symmetric keys (PDA-SEC-017). Distribution to trains and trackside
  is a separate subject.
- On-line distribution must encrypt the payload, because the keys are confidential (PDA-SEC-025). Train control messages have no such
  rule. The difference shows that confidentiality is assigned by need.

Cross-border trains need keys from another domain. That makes key exchange an interoperability subject and not only a security one.

## Legacy considerations

| Topic | Situation | Evidence | Defensive reading |
|---|---|---|---|
| Radio algorithms | EIRENE baseline requires the older algorithms where encryption is used, newer ones optional | PDA-SEC-005 | In line with Release 99 and behind the current generic specification (PDA-SEC-006); do not rely on radio ciphering alone |
| Withdrawn algorithm | A5/2 must not be implemented in mobiles, in Release 99 as well as in Release 19 | PDA-SEC-026, PDA-SEC-004 | Standards do retire algorithms, even in old releases |
| One-way authentication | By design | PDA-SEC-003 | Mutual authentication has to come from a higher layer |
| Group call ciphering | Specified later; not in the baseline and not needed for interoperability | PDA-ASC-009, PDA-REL-010, PDA-LCH-014 | Treat group calls as readable by others and plan their content accordingly |
| EuroRadio code | 64-bit code built from DES | PDA-SEC-011 | Legacy construction; a reason to add a separate security layer, not a statement about exploitability |
| Performance | Call set-up targets apply with authentication and ciphering switched on | PDA-SEC-019 | Speed is no argument for leaving them out |

## Defence in depth

1. **Network layer**: controlled interconnections, separate access point and quality profile for ETCS (PDA-ETC-006).
2. **Transport layer**: TLS where specified.
3. **Application layer**: EuroRadio safety code.
4. **Operations**: role management, incident procedures, fallback rules.
5. **Key management**: separate, with its own protection.

FRMCS follows the same idea with measures in each stratum (PDA-SEC-023). FRMCS certificates also add a duty that GSM-R did not have:
their validity must be maintained throughout the life of a train.

## Migration considerations

| Question to settle | Why it matters |
|---|---|
| Which protections existed only because of the old radio? | They vanish when the bearer changes |
| Who runs the certificate infrastructure? | A new organisational role |
| How do two systems in parallel affect the boundary? | Two paths, two sets of controls; the weaker defines the level |
| What happens to group call membership and roles? | Moves from SIM and register to the service stratum |
| Can security be updated without a new safety approval? | The goal of SUBSET-146 |
| How is transition between the systems handled? | An on-board procedure exists for GSM-R to FRMCS (PDA-FRM-012); check which protection applies at each step |
| Where is group call media mixed? | With central mixing, end-to-end encryption across both systems is not possible (PDA-FRM-011) |

The migration table is a checklist of ours, not a requirement.
