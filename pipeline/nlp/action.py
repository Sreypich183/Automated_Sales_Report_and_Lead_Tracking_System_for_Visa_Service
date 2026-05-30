def get_recommended_action(severity: float,
                            category: str) -> str:
    """
    Rule-based recommended action based on
    severity score and objection category.
    """
    # Critical — act immediately regardless of category
    if severity >= 9:
        return ("Escalate to senior consultant "
                "immediately — critical objection.")
    if severity >= 7:
        return "Priority follow-up required within 24 hours."

    # Category-specific actions
    actions = {
        "Trust": (
            "Share company license, client reviews, "
            "and documented success stories."
        ),
        "Risk / Guarantee Concerns": (
            "Explain refund policy clearly and share "
            "historical visa approval rate."
        ),
        "Price": (
            "Send payment plan options and service "
            "value comparison breakdown."
        ),
        "Comparison / Competitor Claim": (
            "Acknowledge competitor, then highlight "
            "your service quality differences."
        ),
        "Documentation": (
            "Send full document checklist with "
            "step-by-step preparation guide."
        ),
        "Processing Time": (
            "Provide realistic processing timeline "
            "and offer express service option."
        ),
        "Lack of Understanding": (
            "Send clear FAQ document or schedule "
            "a short explanation call."
        ),
        "Convenience / Location": (
            "Offer fully remote document submission "
            "and online consultation."
        ),
        "Employme - Out Of Scope": (
            "Politely clarify service scope and "
            "redirect to correct service type."
        ),
        "Others": (
            "Follow up within 2 business days "
            "with standard consultation script."
        ),
    }
    return actions.get(
        category,
        "Follow up within 2 business days."
    )