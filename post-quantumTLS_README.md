A post-quantum TLS readiness checker. Check if your connections are actually post-quantum, or if a proxy is downgrading them.

pqc-check is a small command-line tool that asks your system OpenSSL 3.5+ binary to handshake with one or more hosts, records the negotiated TLS version and group, retries with X25519MLKEM768 forced, and reads the certificate issuer. If the issuer looks like a known TLS-inspection CA (Zscaler, Palo Alto, Netskope, Fortinet, Cisco Umbrella, Blue Coat / Symantec ProxySG, Forcepoint, and others), the host is labelled INSPECTED-CLASSICAL when the handshake stayed classical. That label is a possible signal, not proof.

Why it matters: browsers and many large sites now negotiate hybrid post-quantum key exchange by default, which protects against "harvest now, decrypt later." An inspecting proxy terminates TLS, so the client only gets the groups the proxy supports. If the proxy does not support post-quantum groups yet, the client leg quietly falls back to classical key exchange.

Scope: this checks key exchange only. It does not check whether certificates or signatures are post-quantum (they are still classical almost everywhere).

What the verdicts mean
Verdict	Meaning
PQ-READY	The default handshake already negotiated a hybrid or pure post-quantum group (usually X25519MLKEM768).
PQ-CAPABLE-NOT-DEFAULT	The server accepted X25519MLKEM768 when we asked for it only. The default path stayed classical — a browser, library, or proxy may be choosing the classical group.
CLASSICAL	Default was classical, and the forced hybrid handshake failed.
INSPECTED-CLASSICAL	Default was classical, and the certificate issuer matched a known inspection CA. Possible inspection, not proof.
ERROR	The handshake did not complete (timeout, refused, or a protocol error).
Requirements
Python 3.9 or newer
OpenSSL 3.5 or newer on the PATH, or passed with --openssl
Optional: rich for a colored terminal table (plain text is used if it is missing)
Optional: OpenSSH ssh for --ssh
macOS still ships LibreSSL as /usr/bin/openssl. LibreSSL cannot offer X25519MLKEM768. Install Homebrew OpenSSL 3 and point --openssl at it.

Install

cd pqc_check
python3 -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows (cmd)
# .venv\Scripts\activate.bat
python -m pip install -e ".[dev]"
If you use uv:


uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev]"
OpenSSL 3.5+
Linux. Check with openssl version. Debian 13 / Fedora recent already ship 3.5. On older distributions, install a 3.5+ package from your vendor or build from openssl.org and pass --openssl /path/to/openssl.

macOS.


brew install openssl@3
# Apple Silicon
pqc-check --openssl /opt/homebrew/opt/openssl@3/bin/openssl example.com
# Intel
pqc-check --openssl /usr/local/opt/openssl@3/bin/openssl example.com
Windows. Install Python 3.9+ and an OpenSSL 3.5+ Windows build, then pass the full path:


pqc-check --openssl "C:\Program Files\OpenSSL-Win64\bin\openssl.exe" example.com
Windows quick start
No virtual environment needed. From the folder that contains pqc_check.py:


python --version
& "C:\Program Files\Git\ucrt64\bin\openssl.exe" version   # must be 3.5+; adjust the path to your OpenSSL
pip install rich                                               # optional, for a colored table
python .\pqc_check.py root333.com pq.cloudflareresearch.com --csv results.csv --openssl "C:\Program Files\Git\ucrt64\bin\openssl.exe"
If PowerShell blocks Activate.ps1, skip the virtual environment and run python .\pqc_check.py directly as above. There's no need to change the execution policy.

Run

# One or more hosts (port 443 is the default)
pqc-check pq.cloudflareresearch.com root333.com www.root333.com
# Hosts from a file (one host or host:port per line; # comments allowed)
pqc-check --hosts-file hosts.txt --csv results.csv --json results.json
# Also check the local SSH client and each host's advertised SSH key-exchange
# (non-interactive, no login, short timeout; SSH uses port 22 unless --ssh-port)
pqc-check --ssh example.com
# Plain table, custom OpenSSL, tighter timeout
pqc-check --plain --timeout 5 --openssl /usr/bin/openssl example.com:443
From this repo without installing the console script:


.venv/bin/python pqc_check.py --plain pq.cloudflareresearch.com
Compare inspected and non-inspected paths (authorized tests only)
This is the most useful check if you sit behind a TLS-inspecting proxy (Zscaler ZIA, Palo Alto, Netskope, and similar). Only do this where your organization's policy allows it, and keep results from work networks internal.

Run pqc-check pq.cloudflareresearch.com on the inspected path.
Run the same command on an approved path that does not inspect TLS (for example a lab network).
Compare. If the site is PQ-READY off-network but CLASSICAL or INSPECTED-CLASSICAL on-network, the proxy is likely the bottleneck, not the website or the browser.
Also confirm in the browser DevTools Security tab who issued the certificate. If the issuer is your security vendor instead of the real site CA, traffic is being inspected.

Command-line options
Option	Purpose
hosts	Targets as host or host:port
--hosts-file FILE	File of targets. Use - for stdin
--openssl PATH	OpenSSL 3.5+ binary
--ssh	Local ssh -Q kex plus a no-login probe of each host
--ssh-bin PATH	ssh binary
--ssh-port N	SSH port (default 22). Independent of the TLS port
--timeout SECONDS	Per-probe timeout (default 8)
--csv FILE / --json FILE	Write machine-readable reports
--plain	Force a plain-text table
Exit status is 0 when every host is PQ-READY, 1 when any host is not, and 2 for usage or OpenSSL problems.

What this script cannot see (vs a browser)
It talks to the host with OpenSSL, not Chrome, Edge, or Firefox. A browser may offer different groups, use HTTP/3 (QUIC), or reuse a session.
It cannot see the second leg of a TLS-inspecting proxy (proxy to origin). A PQ-READY result on an inspected path only describes the browser-to-proxy (or tool-to-proxy) handshake.
Certificate-issuer matching is a heuristic. A corporate CA that is not in the known-vendor list will not be flagged; an unusual name collision could be. That is why the label says possible.
It does not inspect encrypted payloads, does not log in, and does not verify that application data stays on the same group after the handshake.
A result is a point-in-time observation from one network. CDNs and edges vary, so rerun before drawing conclusions.
Key exchange only: PQ-READY does not mean the certificate or signatures are post-quantum, or that the whole site is "quantum-safe."
SSH --ssh only reads the server's advertised key-exchange list. It never authenticates and never runs a command.
Tests

.venv/bin/python -m pytest -q
Tests cover parsing of canned openssl s_client and ssh -vvv output, version detection, inspection-CA matching, and verdicts. They do not open a network connection.

License
Proprietary — Root333 LLC.

