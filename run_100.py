"""Root333 PQC Check - 100 company sweep -> Excel.

Put this file in the same folder as pqc_check.py, then run:
  python -m pip install openpyxl rich
  python run_100.py --openssl "C:\\Program Files\\Git\\ucrt64\\bin\\openssl.exe"

Output: pqc_100_results_<date>.xlsx (Summary, By Industry, Results sheets).
Handshake probes only, against public homepages. Results are point-in-time.
"""
import argparse, csv, datetime, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path

SITES = {
    "Tech": ["google.com", "youtube.com", "microsoft.com", "apple.com", "amazon.com",
             "meta.com", "netflix.com", "github.com", "oracle.com", "ibm.com",
             "salesforce.com", "adobe.com", "intel.com", "nvidia.com", "cisco.com",
             "dell.com", "hp.com", "zoom.us", "dropbox.com", "slack.com"],
    "Cloud & CDN": ["cloudflare.com", "aws.amazon.com", "azure.microsoft.com", "cloud.google.com",
                    "akamai.com", "fastly.com", "digitalocean.com", "vercel.com",
                    "login.microsoftonline.com", "outlook.office365.com"],
    "Security": ["paloaltonetworks.com", "crowdstrike.com", "zscaler.com", "fortinet.com",
                 "okta.com", "sentinelone.com", "checkpoint.com", "proofpoint.com",
                 "rapid7.com", "tenable.com", "splunk.com", "netskope.com",
                 "wiz.io", "cyberark.com", "delinea.com"],
    "Banking & Finance": ["chase.com", "bankofamerica.com", "wellsfargo.com", "citi.com",
                          "usbank.com", "capitalone.com", "goldmansachs.com", "morganstanley.com",
                          "americanexpress.com", "paypal.com", "visa.com", "mastercard.com",
                          "fidelity.com", "schwab.com", "stripe.com"],
    "Retail & Consumer": ["walmart.com", "target.com", "costco.com", "homedepot.com",
                          "bestbuy.com", "ebay.com", "etsy.com", "nike.com",
                          "starbucks.com", "mcdonalds.com"],
    "Healthcare & Insurance": ["unitedhealthgroup.com", "cvs.com", "walgreens.com", "kaiserpermanente.org",
                               "pfizer.com", "jnj.com", "aetna.com", "cigna.com",
                               "anthem.com", "mayoclinic.org"],
    "Telecom & Media": ["verizon.com", "att.com", "t-mobile.com", "comcast.com",
                        "spectrum.com", "nytimes.com", "cnn.com", "bbc.com",
                        "spotify.com", "disney.com"],
    "Government & Education": ["nist.gov", "cisa.gov", "nsa.gov", "irs.gov",
                               "usa.gov", "login.gov", "ssa.gov", "harvard.edu",
                               "mit.edu", "stanford.edu"],
}

def main():
    ap = argparse.ArgumentParser(description="Run PQC Check on 100 company sites and build an Excel report.")
    ap.add_argument("--openssl", help="Path to OpenSSL 3.5+ (passed to pqc_check.py)")
    ap.add_argument("--timeout", default="8", help="Seconds per probe (default 8)")
    ap.add_argument("--label", default="", help="Optional run label, e.g. 'home network'")
    ap.add_argument("--limit", type=int, default=0, help="Test only the first N sites (for a quick trial)")
    args = ap.parse_args()

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
    except ImportError:
        sys.exit("Missing openpyxl. Run: python -m pip install openpyxl")

    here = Path(__file__).resolve().parent
    checker = here / "pqc_check.py"
    if not checker.exists():
        sys.exit(f"pqc_check.py not found next to this script ({here}).")

    industry = {}
    for ind, hosts in SITES.items():
        for h in hosts:
            industry[h] = ind
    hosts = list(industry)
    if args.limit:
        hosts = hosts[: args.limit]

    stamp = datetime.datetime.now()
    tag = stamp.strftime("%Y%m%d_%H%M")
    hosts_file = here / f"hosts_100_{tag}.txt"
    csv_file = here / f"pqc_100_results_{tag}.csv"
    xlsx_file = here / f"pqc_100_results_{tag}.xlsx"
    hosts_file.write_text("\n".join(hosts) + "\n", encoding="utf-8")

    cmd = [sys.executable, str(checker), "--hosts-file", str(hosts_file),
           "--csv", str(csv_file), "--timeout", args.timeout]
    if args.openssl:
        cmd += ["--openssl", args.openssl]
    print(f"Testing {len(hosts)} sites. This takes a few minutes...\n")
    subprocess.run(cmd)
    if not csv_file.exists():
        sys.exit("PQC Check did not write a CSV. Check the OpenSSL path and try again.")

    with csv_file.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    wb = Workbook()
    green = PatternFill("solid", fgColor="C6EFCE")
    amber = PatternFill("solid", fgColor="FFEB9C")
    red = PatternFill("solid", fgColor="FFC7CE")
    grey = PatternFill("solid", fgColor="D9D9D9")
    fills = {"PQ-READY": green, "PQ-CAPABLE-NOT-DEFAULT": amber,
             "CLASSICAL": red, "INSPECTED-CLASSICAL": red, "ERROR": grey}
    head_fill = PatternFill("solid", fgColor="1F2937")
    head_font = Font(bold=True, color="FFFFFF")

    def style_header(ws):
        for c in ws[1]:
            c.fill, c.font = head_fill, head_font
            c.alignment = Alignment(vertical="center")
        ws.freeze_panes = "A2"

    # Results sheet
    ws = wb.active
    ws.title = "Results"
    cols = ["industry", "host", "verdict", "tls_version", "group", "forced_x25519mlkem768",
            "issuer", "cert_sigalg", "inspection_possible", "inspection_vendor", "explanation"]
    ws.append([c.replace("_", " ").title() for c in cols])
    for r in rows:
        r["industry"] = industry.get(r.get("host", ""), "")
        ws.append([r.get(c, "") for c in cols])
        cell = ws.cell(row=ws.max_row, column=3)
        cell.fill = fills.get(r.get("verdict", ""), grey)
    style_header(ws)
    ws.auto_filter.ref = ws.dimensions
    widths = [22, 30, 24, 10, 18, 12, 45, 22, 12, 18, 90]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Summary sheet
    sm = wb.create_sheet("Summary", 0)
    counts = Counter(r.get("verdict", "") for r in rows)
    total = len(rows) or 1
    sm.append(["Root333 PQC Check: 100-company sweep"])
    sm["A1"].font = Font(bold=True, size=14)
    sm.append(["Run time", stamp.strftime("%Y-%m-%d %H:%M")])
    sm.append(["Label", args.label or "(none)"])
    sm.append(["Sites tested", len(rows)])
    sm.append([])
    sm.append(["Verdict", "Count", "Share"])
    hdr = sm.max_row
    for v in ["PQ-READY", "PQ-CAPABLE-NOT-DEFAULT", "CLASSICAL", "INSPECTED-CLASSICAL", "ERROR"]:
        sm.append([v, counts.get(v, 0), counts.get(v, 0) / total])
        sm.cell(row=sm.max_row, column=1).fill = fills[v]
        sm.cell(row=sm.max_row, column=3).number_format = "0%"
    for c in sm[hdr]:
        c.fill, c.font = head_fill, head_font
    sm.append([])
    notes = [
        "Notes",
        "Key exchange only. Certificates are still classical (RSA/ECDSA); this does not test ML-DSA.",
        "PQ-READY means hybrid X25519MLKEM768 by default. It does not mean the whole site is quantum-safe.",
        "Results are point-in-time and reflect the network path you ran from.",
        "If a TLS-inspecting proxy is in the path, you are seeing the client-to-proxy leg only.",
    ]
    for n in notes:
        sm.append([n])
    sm.cell(row=sm.max_row - len(notes) + 1, column=1).font = Font(bold=True)
    sm.column_dimensions["A"].width = 30
    sm.column_dimensions["B"].width = 12
    sm.column_dimensions["C"].width = 10

    # By Industry sheet
    bi = wb.create_sheet("By Industry", 1)
    verdicts = ["PQ-READY", "PQ-CAPABLE-NOT-DEFAULT", "CLASSICAL", "INSPECTED-CLASSICAL", "ERROR"]
    bi.append(["Industry"] + verdicts + ["Total", "% PQ-READY"])
    per = defaultdict(Counter)
    for r in rows:
        per[r["industry"]][r.get("verdict", "")] += 1
    for ind in SITES:
        if ind not in per:
            continue
        c = per[ind]
        t = sum(c.values())
        bi.append([ind] + [c.get(v, 0) for v in verdicts] + [t, c.get("PQ-READY", 0) / t if t else 0])
        bi.cell(row=bi.max_row, column=len(verdicts) + 3).number_format = "0%"
    style_header(bi)
    bi.column_dimensions["A"].width = 26
    for i in range(2, len(verdicts) + 4):
        bi.column_dimensions[get_column_letter(i)].width = 16

    wb.save(xlsx_file)
    hosts_file.unlink(missing_ok=True)
    print(f"\nExcel report: {xlsx_file}")
    print(f"Raw CSV:      {csv_file}")
    for v in verdicts:
        print(f"  {v:<24}{counts.get(v, 0)}")

if __name__ == "__main__":
    main()
