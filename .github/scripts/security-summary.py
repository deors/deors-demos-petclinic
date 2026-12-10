import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter


scanner, report_path, outcome, artifact, artifact_url = sys.argv[1:]
counts = Counter()
error = None

try:
    if scanner == "ZAP":
        root = ET.parse(report_path).getroot()
        if root.tag != "OWASPZAPReport":
            raise ValueError("unexpected report format")
        for alert in root.findall("./site/alerts/alertitem"):
            risk = alert.findtext("riskcode")
            counts[{"3": "HIGH", "2": "MEDIUM", "1": "LOW", "0": "INFORMATIONAL"}.get(risk, "UNKNOWN")] += 1
        unit = "alert types"
    else:
        with open(report_path, encoding="utf-8") as report:
            data = json.load(report)
        if scanner == "Dependency-Check":
            for dependency in data["dependencies"]:
                for vulnerability in dependency.get("vulnerabilities", []):
                    severity = vulnerability.get("severity", "UNKNOWN").upper()
                    counts[severity if severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW") else "UNKNOWN"] += 1
            unit = "vulnerabilities per dependency"
        elif scanner == "Trivy":
            if "SchemaVersion" not in data:
                raise ValueError("unexpected report format")
            for result in data.get("Results", []) or []:
                for vulnerability in result.get("Vulnerabilities", []) or []:
                    severity = vulnerability.get("Severity", "UNKNOWN").upper()
                    counts[severity if severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW") else "UNKNOWN"] += 1
            unit = "vulnerabilities per target"
        else:
            raise ValueError("unknown scanner")
except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError):
    error = "Report unavailable or invalid; findings cannot be determined."

with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
    summary.write(f"## {scanner} findings\n\n")
    summary.write(f"Scan/report step outcome: **{outcome or 'skipped'}**.\n\n")
    if error:
        summary.write(f"**{error}**\n\n")
    else:
        if outcome != "success":
            summary.write("**The scan or report step did not succeed; findings may be incomplete.**\n\n")
        if scanner == "ZAP" and os.environ.get("VERIFY_OUTCOME") != "success":
            summary.write("**Verification did not succeed; ZAP may not have seen all expected traffic.**\n\n")
        summary.write(f"Counts are {unit}.\n\n| Severity | Count |\n| --- | ---: |\n")
        for severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL", "UNKNOWN"):
            summary.write(f"| {severity.title()} | {counts[severity]} |\n")
        summary.write("\n")
    if artifact_url:
        summary.write(f"Full report: [{artifact}]({artifact_url}).\n")
    else:
        summary.write("Full report artifact was not uploaded.\n")
