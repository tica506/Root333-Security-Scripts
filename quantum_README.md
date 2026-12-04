# Root333 Quantum Clock

**When does each system's encrypted data become breakable, and what do we fix first?**

The Quantum Clock turns a crypto inventory into a ranked, dated migration plan. For every system it estimates
the chance that data stolen today will be decrypted while it is still sensitive, when that system's encryption
could fall to a quantum computer, and the latest safe date to start upgrading. All of it comes from a transparent,
cited, editable model.

It is the add-on to the **Root333 Quantum Exposure Evidence Pack**: it reads the scanner's `evidence.json`
or its CycloneDX `cbom.json` directly.

> Demo environment. No real client data was used or exposed.

---

## Quick start

```bash
cd /workspace/qlab-uv/quantum_clock
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -e '.[quantum,dev]'

# Demo bank (16 fictional systems), with the Qiskit Aer Shor demo
.venv/bin/quantum-clock run --inventory data/demo_bank_inventory.yaml --out output/demo_bank --quantum-demo

# Straight from the PQC scanner (read-only)
.venv/bin/quantum-clock run --inventory ../pqc_scanner/output/evidence/cbom.json --out output/scanner_cbom

# Interactive view with scenario sliders: http://127.0.0.1:8334
.venv/bin/quantum-clock serve --inventory data/demo_bank_inventory.yaml

# Tests
.venv/bin/python -m pytest -q
```

`run` options: `--scenario blended|conservative|median|aggressive`, `--runs`, `--seed`, `--as-of YYYY-MM-DD`,
`--assumptions my.yaml`, `--progress-factor 2`, `--tolerance 0.10`, `--no-pdf`, `--quantum-demo`.

### Outputs (in `--out`)

| File | What it is |
|---|---|
| `results.json` | Every number, per system and portfolio, plus the scenario robustness check |
| `quantum_clock_report.html` / `.pdf` | Executive report: summary page, ranked list, timeline, method in plain language, technical annex |
| `timeline.png`, `crqc_curve.png` | Charts |
| `assumptions_used.yaml` | Exact copy of the assumptions behind this run (audit trail) |
| `shor15_demo.json` / `.png` | Simulator-only Shor period-finding run (with `--quantum-demo`) |

---

## Methodology

### 1. Mosca's inequality as a probability, not a date

For each asset, with **X** = how long data must stay secret, **Y** = how long migration takes, and **Z** = time until
a cryptographically relevant quantum computer (CRQC) can break it:

```
already late      ⇔  X + Y > Z         → P_late    = P(T_alg < t0 + X + Y)
exposed if taken  ⇔  X > Z             → P_exposed = P(T_alg < t0 + X)
```

X and Y are triangular distributions `[low, likely, high]` from the inventory. Z is sampled.

### 2. Z: when a CRQC arrives (Global Risk Institute 2025)

The GRI / evolutionQ *Quantum Threat Timeline Report 2025* (published March 2026, 26 experts) gives the average
probability of a CRQC, defined as breaking RSA-2048 within 24 hours:

| Within | 5 y | 10 y | 15 y | 20 y | 30 y |
|---|---|---|---|---|---|
| Pessimistic | 5% | 28% | 51% | 69% | 81% |
| Mid-point | 10% | 38% | 61% | 77% | 87% |
| Optimistic | 15% | 49% | 70% | 86% | 93% |

The model linearly interpolates a CDF between the pessimistic (λ=0) and optimistic (λ=1) curves, conditions on
no CRQC existing at the analysis date, and samples by inverse transform. Mass beyond 30 years is "after horizon".

### 3. From RSA-2048 to every algorithm

Algorithms need different machine sizes. Using published physical-qubit estimates (planar surface code, 0.1% gate
error, 1 µs cycle) and a hardware doubling time *d*:

```
T_alg = T_ref + d · [ log2(Q_alg / Q_ref) − log2(k) + ε_family ]
```

| Algorithm | Physical qubits | Basis | Source |
|---|---|---|---|
| RSA-2048 (reference) | < 1 M (897,864 computed) | reported | Gidney 2025 |
| RSA-3072 / 4096 | 1.46 M / 1.92 M | derived (logical-qubit ratio 2043/1399, 2692/1399) | Gidney 2025 Table 5 |
| ECC 256-bit (P-256, X25519, Ed25519) | < 0.5 M | reported for secp256k1; applied to all 256-bit prime curves | Babbush et al. 2026 |
| ECC P-384 / P-521 | 0.75 M / 1.02 M | derived (~4.5n space scaling) | Babbush et al. 2026, Roetteler et al. 2017 |
| Finite-field DH-2048 | 1 M | assumption (≈ RSA of same size) | Gidney & Ekerå 2021 |
| ML-KEM, ML-DSA, SLH-DSA, LMS/XMSS, hybrids | none | no known quantum attack | FIPS 203/204/205 |
| AES-128 / AES-256 | n/a (Grover) | ≥ PQC Category 1 per NIST IR 8547 | Grover 1996 |

Hardware doubling time: conservative 2.0 y (assumption), median 1.5 y (assumption), aggressive 1.2 y (derived from
IBM's roadmap: 200 logical qubits in 2029 → 2000 in 2033). The **blended** default samples λ ~ U(0,1) and
d ~ Triangular(1.2, 1.5, 2.0) per run, so scenario uncertainty is inside the bands.

### 4. Monte Carlo and outputs

20,000 runs (seeded, reproducible), common random numbers across assets. Per asset:

- **P(exposed)** for data harvested today, **P(late)** (Mosca violated if migration starts today)
- **Break window**: 10th / 50th / 90th percentile of T_alg
- **Start by**: q_α(T_alg − X − Y) with α = 10% (starting then leaves ≤ 10% chance of being late)
- **Regulatory start-by**: earliest applicable deadline − likely migration time
- **Priority** = 100 × P(late) × sensitivity/5 × criticality/5, with the breakdown in `results.json`
- **Status**: Already late (P(late) ≥ 50%), Start within 12 months (≥ 25%), Plan and budget now (≥ 10%), Schedule

### 5. Regulatory clocks

| Date | Rule |
|---|---|
| After 2030 / after 2035 | NIST IR 8547 (final, Oct 2026): quantum-vulnerable RSA/ECDSA/EdDSA/DH/ECDH deprecated, then disallowed |
| Dec 31, 2030 / Dec 31, 2031 | OMB M-26-15 (EO 14412): federal high-value / high-impact systems on PQC key establishment, then signatures (`federal_high_impact: true`) |
| 2030 / 2033 | CNSA 2.0 exclusive use (signing and networking 2030; web, cloud, OS, niche and legacy 2033), used as a benchmark |

### 6. Quantum touch (simulator only)

`quantum_clock/quantum_demo.py` runs Shor period finding for N = 15 (a = 7, 8 counting qubits, 12 qubits total) on
the local Qiskit Aer simulator. It recovers period 4 and factors 3 × 5, then shows how logical-qubit counts scale to
RSA-2048 (1,399 logical qubits, 6.5 × 10⁹ Toffolis). No real hardware, no accounts.

---

## Inventory format

```yaml
organization: "Example Bank"
systems:
  - id: pii-archive
    name: "Customer PII archive"
    crypto: {algorithm: "RSA-4096 key wrap", use: key-wrap}   # or key-exchange, signature, code-signing, data-at-rest
    data_shelf_life_years: [20, 25, 30]                        # or a single number (±25% is applied)
    migration_years: [3, 4, 6]
    sensitivity: 5          # 1-5
    criticality: 3          # 1-5
    category: custom-legacy # software-signing | networking | web-cloud | operating-system | niche | custom-legacy
    federal_high_impact: false
```

Scanner `evidence.json` and CycloneDX `cbom.json` are auto-detected. Their secrecy labels (`long`, `medium`, …) map to
default year ranges in `assumptions.yaml`, labelled as assumptions. Findings that name only a library (for example
"go" or "java") are modelled as RSA-2048 and flagged `assumed` until confirmed. Configs the scanner verified as hybrid
stay safe.

---

## Limitations (read before quoting a date)

- **The model is only as good as its expert-estimate inputs.** Z comes from an average of 26 experts' opinions, not a
  measurement. Treat dates as planning ranges.
- GRI's CRQC is "RSA-2048 in 24 hours"; Gidney's estimate is "under a week". Only machine-size ratios matter here, so
  this affects the anchor, not the ranking. For harvest-now-decrypt-later, runtime of hours versus a week does not change
  exposure.
- Resource estimates keep falling (20 M → < 1 M qubits for RSA-2048 between 2019 and 2025). Use `--progress-factor` for
  sensitivity analysis.
- A single doubling-time parameter stands in for lumpy, multi-dimensional hardware progress (qubit count, error rates,
  connectivity, speed).
- Covert or classified capability, side channels, implementation bugs and classical cryptanalysis are out of scope.
- The survey anchor year (mid-2025) and the 30-year tail treatment are assumptions.
- Signature assets reuse the inequality with X = how long signatures must stay trustworthy; forgery risk, not
  decryption, is what is being measured.
- The ECC-256 physical estimate is for secp256k1. Applying it to P-256 and Curve25519 assumes similar cost for 256-bit
  prime-field curves.

---

## Layout

```
quantum_clock/
  assumptions.yaml   every constant, with citation, URL and basis tag
  assumptions.py     load, validate (numeric checks, CDF monotonicity, source references)
  algorithms.py      name → model key (RSA/ECC/DH/PQC/hybrid/AES)
  inventory.py       native YAML/JSON, scanner evidence.json, CycloneDX CBOM
  model.py           Z sampling, per-algorithm arrival, Monte Carlo, Mosca outputs, priority, regulation
  report.py          HTML (Jinja2) + PDF (headless Chrome)
  charts.py          timeline and CRQC curve (matplotlib)
  web/app.py         Flask view on 127.0.0.1:8334 (refuses non-localhost binds)
  quantum_demo.py    Qiskit Aer Shor N=15 + scaling table
data/demo_bank_inventory.yaml   16 fictional bank systems
tests/                           pytest suite
visuals/                         report page 1, timeline, web view, Shor demo
```

© Root333 LLC. Proprietary prototype.
