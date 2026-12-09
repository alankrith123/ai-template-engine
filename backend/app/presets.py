"""Starter outlines offered when creating a project."""

from app.schemas import PresetOut, SectionBase


def _s(title: str, focus: str, tone: str = "professional", length: str = "medium") -> SectionBase:
    return SectionBase(title=title, focus=focus, tone=tone, length=length)


PRESETS: dict[str, PresetOut] = {
    p.id: p
    for p in [
        PresetOut(
            id="business_report",
            name="Business report",
            description="Findings and recommendations for decision makers.",
            sections=[
                _s("Executive Summary", "key findings and recommendations", "concise"),
                _s("Background", "context, scope and objectives", "formal", "short"),
                _s("Analysis", "detailed analysis with supporting data", "analytical", "long"),
                _s("Recommendations", "concrete next steps and their expected impact", "decisive"),
                _s("Conclusion", "summary of the main points", "formal", "short"),
            ],
        ),
        PresetOut(
            id="research_summary",
            name="Research summary",
            description="Condense papers, notes or lectures into a structured brief.",
            sections=[
                _s("Overview", "what the sources cover and why it matters", "neutral", "short"),
                _s("Key Concepts", "the main ideas and definitions", "explanatory", "long"),
                _s("Methods and Evidence", "how the claims are supported", "analytical"),
                _s("Open Questions", "limitations, disagreements and gaps", "neutral", "short"),
            ],
        ),
        PresetOut(
            id="project_proposal",
            name="Project proposal",
            description="Pitch a project: problem, plan, cost and risks.",
            sections=[
                _s("Problem Statement", "the problem and who it affects", "persuasive", "short"),
                _s("Proposed Solution", "what will be built and how it solves the problem", "persuasive", "long"),
                _s("Timeline and Milestones", "phases, deliverables and dates"),
                _s("Budget and Resources", "costs, people and tools needed", "precise", "short"),
                _s("Risks and Mitigations", "what could go wrong and how to handle it", "analytical"),
            ],
        ),
        PresetOut(
            id="blank",
            name="Blank",
            description="Start with an empty outline.",
            sections=[],
        ),
    ]
}
