"""Prueba reproducible con langgraph==1.0.8 y sin servicios externos."""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Ticket(TypedDict, total=False):
    asunto: str
    resultado: str


def tramite(ticket: Ticket):
    if "reembolso" in ticket["asunto"].lower():
        decision = interrupt({"aprobar": ticket["asunto"]})
        return {"resultado": "Simulación aprobada" if decision else "Simulación detenida"}
    return {"resultado": "Consulta clasificada"}


def run():
    builder = StateGraph(Ticket)
    builder.add_node("tramite", tramite)
    builder.add_edge(START, "tramite")
    builder.add_edge("tramite", END)
    flow = builder.compile(checkpointer=InMemorySaver())
    general = flow.invoke({"asunto": "Cambiar mi contraseña"}, {"configurable": {"thread_id": "1"}})
    assert general["resultado"] == "Consulta clasificada"
    print("Consulta general: clasificada sin pausa.")

    for number, approval in enumerate((True, False), start=2):
        config = {"configurable": {"thread_id": str(number)}}
        paused = flow.invoke({"asunto": "Reembolso del pedido 123"}, config)
        assert "__interrupt__" in paused and "resultado" not in paused
        result = flow.invoke(Command(resume=approval), config)
        expected = "Simulación aprobada" if approval else "Simulación detenida"
        assert result["resultado"] == expected
        print(f"Reembolso: pausa comprobada. {expected}.")


if __name__ == "__main__":
    run()
