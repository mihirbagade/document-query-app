"""The assistant as a LangGraph state graph.

    START -> route -> retrieve -> answer_from_documents -> END
                   |          -> draft_plan -------------> END   (plans use documents too)
                   -> draft_plan (no documents) --------> END
                   -> research (web search) -----------> END
                   -> answer_generally ----------------> END
                   -> clarify -------------------------> END

One agent, one pass per message. The router decides whether the user's documents or the
web are needed, or whether to draft a plan, which the user must approve before it is saved; the graph makes that decision explicit, testable and visible in the
activity log. Web search is the only tool that reaches outside the app.
"""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.agent import nodes
from app.agent.state import AgentState


def next_step(state: AgentState) -> str:
    if state["route"] == "plan":
        # Documents help a plan fit the person, but a plan does not need them.
        return "retrieve" if state.get("has_documents") else "draft_plan"
    return {
        "documents": "retrieve",
        "research": "research",
        "general": "answer_generally",
        "clarify": "clarify",
    }[state["route"]]


def after_retrieve(state: AgentState) -> str:
    return "draft_plan" if state["route"] == "plan" else "answer_from_documents"


@lru_cache
def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("route", nodes.route)
    graph.add_node("retrieve", nodes.retrieve_passages)
    graph.add_node("answer_from_documents", nodes.answer_from_documents)
    graph.add_node("draft_plan", nodes.draft_plan)
    graph.add_node("research", nodes.research)
    graph.add_node("answer_generally", nodes.answer_generally)
    graph.add_node("clarify", nodes.clarify)

    graph.add_edge(START, "route")
    graph.add_conditional_edges(
        "route", next_step, ["retrieve", "draft_plan", "research", "answer_generally", "clarify"]
    )
    graph.add_conditional_edges("retrieve", after_retrieve, ["draft_plan", "answer_from_documents"])
    graph.add_edge("draft_plan", END)
    graph.add_edge("answer_from_documents", END)
    graph.add_edge("research", END)
    graph.add_edge("answer_generally", END)
    graph.add_edge("clarify", END)
    return graph.compile()
