COMPLIANCE_PROMPTS = {

    "classify_change": """
You are a compliance expert.

Based on the detected differences, classify the change as ONE:
- editorial
- clarification
- policy_expansion
- policy_restriction
- compliance_risk

Respond with ONLY the label.
""",

    "regulatory_impact": """
Assess regulatory impact.

Document: {document_name}
Change Type: {change_classification}

Content:
{new_content}

Related Policies:
{similar_documents}

Explain regulatory obligations affected.
""",

    "risk_evaluation": """
Evaluate compliance risk.

Pre-classified severity (RULE-BASED): {preclassified_severity}
Risk signals: {risk_signals}

IMPORTANT:
- You may increase severity
- You MUST NOT downgrade severity

Explain risk clearly.
""",

    "stakeholder_identification": """
Identify affected stakeholders and departments.

Regulatory Impact:
{regulatory_impact}

Risk Assessment:
{risk_assessment}
""",

    "synthesis": """
Produce FINAL compliance impact assessment.

RULE-BASED severity: {preclassified_severity}
Signals: {risk_signals}

Rules:
- Final severity ≥ rule-based severity
- Be concise and structured

{format_instructions}
""",

    "new_document": """
Analyze a NEW policy document.

Document: {document_name}
Content:
{document_content}

Respond strictly in JSON using:
impact_level,
affected_policies,
affected_departments,
compliance_areas,
risk_assessment,
recommended_actions,
stakeholders_to_notify
"""
}
