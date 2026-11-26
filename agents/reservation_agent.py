from datetime import date, datetime
from typing import Dict, Tuple
from langchain.agents import create_openai_tools_agent, AgentExecutor
from langchain.memory import ConversationBufferMemory
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from services.reservation_service import ReservationService
from agents.tools import create_tools

_SESSION_TTL_HOURS = 2
_MAX_SESSIONS = 500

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
    """Manages per-user agent sessions to support multi-turn conversations.

    Sessions expire after _SESSION_TTL_HOURS of inactivity and the cache is
    capped at _MAX_SESSIONS to avoid unbounded memory growth.  When the cap is
    reached the oldest session is evicted first.

    db_factory is a callable that returns a fresh SQLAlchemy Session; the
    manager opens one per process_message call and closes it afterwards,
    avoiding long-lived open connections.
    """

    def __init__(self, db_factory, llm):
        self.db_factory = db_factory
        self.llm = llm
        # value: (AgentExecutor, last_used_datetime)
        self._sessions: Dict[str, Tuple[AgentExecutor, datetime]] = {}

    def process_message(self, user_id: str, message: str) -> str:
        self._evict_expired()
        if user_id not in self._sessions:
            if len(self._sessions) >= _MAX_SESSIONS:
                self._evict_oldest()
            # Fresh agent per session so today's date is always current
            db = self.db_factory()
            service = ReservationService(db)
            self._sessions[user_id] = (create_agent(service, self.llm), datetime.utcnow(), db)
        executor, _, _ = self._sessions[user_id]
        self._sessions[user_id] = (executor, datetime.utcnow(), self._sessions[user_id][2])
        return executor.invoke({"input": message})["output"]

    def clear_session(self, user_id: str) -> None:
        entry = self._sessions.pop(user_id, None)
        if entry:
            entry[2].close()

    def _evict_expired(self) -> None:
        cutoff = datetime.utcnow().timestamp() - _SESSION_TTL_HOURS * 3600
        expired = [
            uid for uid, (_, ts, _db) in self._sessions.items()
            if ts.timestamp() < cutoff
        ]
        for uid in expired:
            self._sessions[uid][2].close()
            del self._sessions[uid]

    def _evict_oldest(self) -> None:
        oldest = min(self._sessions, key=lambda uid: self._sessions[uid][1])
        self._sessions[oldest][2].close()
        del self._sessions[oldest]
