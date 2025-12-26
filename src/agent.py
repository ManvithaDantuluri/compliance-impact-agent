import logging
from typing import Dict, List, TypedDict

from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel

from config.prompts import COMPLIANCE_PROMPTS
from src.severity_engine import calculate_severity

logger = logging.getLogger(__name__)


# ===================== OUTPUT MODEL =====================

class ImpactAnalysis(BaseModel):
    impact_level: str
    affected_policies: List[str]
    affected_departments: List[str]
    compliance_areas: List[str]
    risk_assessment: str
    recommended_actions: List[str]
    stakeholders_to_notify: List[str]


# ===================== STATE =====================

class AgentState(TypedDict):
    document_name: str
    old_content: str
    new_content: str
    changes: Dict
    similar_documents: List[Dict]

    change_classification: str
    regulatory_impact: Dict
    risk_assessment: Dict
    stakeholder_analysis: Dict

    preclassified_severity: str
    severity_signals: Dict

    impact_analysis: Dict


# ===================== AGENT =====================

class ComplianceAgent:

    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
            max_retries=2,
        )
        self.parser = PydanticOutputParser(pydantic_object=ImpactAnalysis)
        self.workflow = self._build_workflow()
        self.app = self.workflow.compile()

    # ---------------- WORKFLOW ----------------

    def _build_workflow(self):
        g = StateGraph(AgentState)

        g.add_node("classify_change", self._classify_change)
        g.add_node("assess_regulatory_impact", self._assess_regulatory_impact)
        g.add_node("evaluate_risk", self._evaluate_risk)
        g.add_node("identify_stakeholders", self._identify_stakeholders)
        g.add_node("synthesize", self._synthesize)

        g.set_entry_point("classify_change")
        g.add_edge("classify_change", "assess_regulatory_impact")
        g.add_edge("assess_regulatory_impact", "evaluate_risk")
        g.add_edge("evaluate_risk", "identify_stakeholders")
        g.add_edge("identify_stakeholders", "synthesize")
        g.add_edge("synthesize", END)

        return g

    # ---------------- NODES ----------------

    def _classify_change(self, state):
        p = ChatPromptTemplate.from_template(COMPLIANCE_PROMPTS["classify_change"])
        state["change_classification"] = (p | self.llm).invoke({
            "changes": str(state["changes"])
        }).content.strip()
        return state

    def _assess_regulatory_impact(self, state):
        p = ChatPromptTemplate.from_template(COMPLIANCE_PROMPTS["regulatory_impact"])
        state["regulatory_impact"] = {
            "analysis": (p | self.llm).invoke({
                "document_name": state["document_name"],
                "new_content": state["new_content"][:3000],
                "change_classification": state["change_classification"],
                "similar_documents": state["similar_documents"]
            }).content
        }
        return state

    def _evaluate_risk(self, state):
        p = ChatPromptTemplate.from_template(COMPLIANCE_PROMPTS["risk_evaluation"])
        state["risk_assessment"] = {
            "evaluation": (p | self.llm).invoke({
                "preclassified_severity": state["preclassified_severity"],
                "risk_signals": state["severity_signals"]
            }).content
        }
        return state

    def _identify_stakeholders(self, state):
        p = ChatPromptTemplate.from_template(COMPLIANCE_PROMPTS["stakeholder_identification"])
        state["stakeholder_analysis"] = {
            "stakeholders": (p | self.llm).invoke({
                "regulatory_impact": state["regulatory_impact"],
                "risk_assessment": state["risk_assessment"]
            }).content
        }
        return state

    def _synthesize(self, state):
        p = ChatPromptTemplate.from_template(COMPLIANCE_PROMPTS["synthesis"])
        raw = (p | self.llm).invoke({
            "preclassified_severity": state["preclassified_severity"],
            "risk_signals": state["severity_signals"],
            "format_instructions": self.parser.get_format_instructions()
        })

        parsed = self.parser.parse(raw.content)

        # 🔒 NEVER downgrade severity
        levels = ["low", "medium", "high", "critical"]
        parsed.impact_level = max(
            parsed.impact_level,
            state["preclassified_severity"],
            key=lambda x: levels.index(x)
        )

        state["impact_analysis"] = parsed.dict()
        return state

    # ===================== PUBLIC API =====================

    def analyze_document_change(self, old, new, change, doc_name, similar_docs):
        try:
            # 🔥 RULE-BASED PRE-SEVERITY
            severity = calculate_severity(old, new)

            result = self.app.invoke({
                "document_name": doc_name,
                "old_content": old,
                "new_content": new,
                "changes": change,
                "similar_documents": similar_docs,
                "preclassified_severity": severity["impact_level"],
                "severity_signals": severity["signals"],
            })

            return result["impact_analysis"]

        except Exception as e:
            logger.error(f"LLM failed, using fallback severity: {e}")

            severity = calculate_severity(old, new)

            return {
                "impact_level": severity["impact_level"],
                "affected_policies": ["Privacy Policy"],
                "affected_departments": ["Legal", "Security"],
                "compliance_areas": ["Data Protection", "GDPR"],
                "risk_assessment": "LLM unavailable. Impact assessed using rule-based severity engine.",
                "recommended_actions": [
                    "Manual compliance review required",
                    "Confirm regulatory timelines",
                ],
                "stakeholders_to_notify": ["DPO", "Legal Head"],
            }
