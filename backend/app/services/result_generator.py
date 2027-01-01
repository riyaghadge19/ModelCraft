def generate_result(data: dict) -> dict:
    findings = data.get("findings") or []
    evidence = data.get("evidence") or []
    limitations = data.get("limitations") or []

    if not findings:
        status = "incomplete"
        conclusion = (
            "No findings were generated. A reliable conclusion "
            "cannot be produced from the supplied information."
        )
    elif not evidence:
        status = "partial"
        conclusion = (
            "Findings are available, but supporting evidence "
            "is missing. Treat these findings as unverified."
        )
    else:
        status = "completed"
        conclusion = (
            "Findings and supporting evidence are available. "
            "Review the evidence and limitations before relying "
            "on this result."
        )

    sections = [
        f"Module: {data.get('module', 'Not specified')}",
        f"Status: {status}",
        "",
        "Conclusion:",
        conclusion,
        "",
        "Findings:"
    ]

    sections.extend(
        [f"- {item}" for item in findings] or ["- No findings available."]
    )

    sections.append("")
    sections.append("Evidence:")
    sections.extend(
        [f"- {item}" for item in evidence] or ["- No evidence available."]
    )

    sections.append("")
    sections.append("Limitations:")
    sections.extend(
        [f"- {item}" for item in limitations] or ["- None supplied."]
    )

    return {
        "status": status,
        "result_text": "\n".join(sections)
    }
