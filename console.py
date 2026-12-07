"""Console demo for the reservation agent. Runs without Telegram."""

import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import settings
from models.database import Base
from services.reservation_service import ReservationService


def build_process_fn(service: ReservationService):
    if not settings.openai_api_key:
        print("Error: falta OPENAI_API_KEY en el .env", file=sys.stderr)
        sys.exit(1)

    from langchain_openai import ChatOpenAI

    from agents.reservation_agent import create_agent

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.openai_api_key,
    )
    executor = create_agent(service, llm)
    print("Modelo: gpt-4o-mini\n")
    return lambda msg: executor.invoke({"input": msg})["output"]


def main() -> None:
    engine = create_engine(settings.database_url)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    service = ReservationService(db)
    process = build_process_fn(service)

    print("=" * 40)
    print("   Agente de Reservas de Autos")
    print("=" * 40)
    print("Escribí tu consulta (Ctrl+C para salir)\n")

    while True:
        try:
            user_input = input("Vos: ").strip()
            if not user_input:
                continue
            response = process(user_input)
            print(f"\nAgente: {response}\n")
        except KeyboardInterrupt:
            print("\n\nHasta luego!")
            break

    db.close()


if __name__ == "__main__":
    main()
