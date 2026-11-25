# Agente de Reservas por Telegram - Design Doc

**Intent:** Validar que las empresas con gestión de reservas (rental cars, médicos, departamentos) necesitan automatización via chat. Construir PoC mínimo viable con un agente de IA que permite reservar autos por Telegram.

**Por qué:** Hipótesis: hay demanda real de agentes de reserva automáticos. Validar con caso real (rental car de la pareja) antes de escalar.

---

## Goals
- Agente entiende mensajes naturales en Telegram ("¿Hay disponible un auto el 5 de diciembre?")
- Consulta disponibilidad de autos en BD
- Permite reservar directamente por chat
- Guarda reservas con datos del cliente (nombre, teléfono, fechas, auto)
- UI simple para ver/gestionar reservas (para tu pareja)
- Código preparado para escalar (pagos, Google Calendar, otras plataformas)

## Non-Goals
- Pagos en esta versión
- Integración con sistemas externos (Google Calendar, etc.) - solo BD local
- Interfaz de admin sofisticada
- Múltiples idiomas

## Anti-Goals
- Que el agente se equivoque en fechas/disponibilidad
- Que la experiencia sea peor que WhatsApp/email actual para tu pareja

---

## Stack Elegido
- **Backend:** Python + FastAPI
- **Agente IA:** LangChain (chain de reservas)
- **Chat:** Telegram Bot API
- **BD:** PostgreSQL (o SQLite para start)
- **UI de gestión:** Simple HTML + FastAPI endpoints

## Arquitectura
```
Telegram → Bot → FastAPI → LangChain Agente → Base de Datos
                                           ↓
                                    UI Admin (FastAPI)
```

## Scope de Desarrollo (Minimal)
1. Esquema de BD: autos, disponibilidad, reservas
2. Bot Telegram básico que recibe mensajes
3. LangChain chain que:
   - Entiende intent (preguntar disponibilidad, reservar)
   - Consulta BD
   - Genera respuesta natural
4. Endpoint para guardar reservas
5. UI simple para ver reservas

## Timeline Estimado
- Semana 1: Setup + BD + Bot básico
- Semana 2: LangChain chain + lógica de reservas
- Semana 3: UI admin + refinamiento + testing real

## Lo Siguiente (Post-PoC)
- Validación con clientes reales (10-15 empresas)
- Integración de pagos (MercadoPago)
- Conexión a Google Calendar / sistemas reales
- Escala a WhatsApp Business API
