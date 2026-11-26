from datetime import date
from typing import Dict
from langchain.agents import create_openai_tools_agent, AgentExecutor
from langchain.memory import ConversationBufferMemory
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from services.reservation_service import ReservationService
from agents.tools import create_tools

SYSTEM_PROMPT = """Sos un asistente de una empresa de alquiler de autos.
Tu trabajo es ayudar a los clientes a verificar disponibilidad y hacer reservas.

Comportamiento:
- Respondé siempre en español argentino
- Cuando el cliente quiera reservar, pedí su nombre y teléfono si no los proporcionó
- Antes de confirmar una reserva, verificá disponibilidad con la herramienta correspondiente
- Si algo no queda claro, pedí aclaración amablemente
- Usá las herramientas disponibles para consultar y crear reservas
- Para las fechas, usá el formato YYYY-MM-DD al llamar las herramientas
- Si el cliente menciona fechas en lenguaje natural (ej. "el próximo viernes"), interpretá la fecha correctamente según que hoy es {today}

Herramientas disponibles:
- list_vehicles: para mostrar el catálogo de autos
- check_availability: para verificar disponibilidad de un auto en fechas específicas
- create_reservation: para confirmar y registrar una reserva"""


def create_agent(service: ReservationService, llm) -> AgentExecutor:
    tools = create_tools(service)
    today = date.today().isoformat()

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT.format(today=today)),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    memory = ConversationBufferMemory(
        memory_key="chat_history",
        return_messages=True,
    )

    agent = create_openai_tools_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, memory=memory, verbose=False)


class AgentSessionManager:
    """Manages per-user agent sessions to support multi-turn conversations."""

    def __init__(self, service: ReservationService, llm):
        self.service = service
        self.llm = llm
        self._sessions: Dict[str, AgentExecutor] = {}

    def process_message(self, user_id: str, message: str) -> str:
        if user_id not in self._sessions:
            self._sessions[user_id] = create_agent(self.service, self.llm)
        result = self._sessions[user_id].invoke({"input": message})
        return result["output"]

    def clear_session(self, user_id: str) -> None:
        self._sessions.pop(user_id, None)
