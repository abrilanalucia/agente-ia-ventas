import json
import logging
import os
import threading
import uuid
from datetime import date
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from google.genai import errors

load_dotenv()
logger = logging.getLogger("agente")

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("Falta GEMINI_API_KEY en el archivo .env")

client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(
        timeout=60000,
        retry_options=types.HttpRetryOptions(attempts=3), # <-- Agrega esto
    ),
)

app = FastAPI(title="Agente de Ventas IA")

BASE_DIR = Path(__file__).parent
catalogo = json.loads((BASE_DIR / "catalogo.json").read_text(encoding="utf-8"))

# --- Citas (en memoria; usa una base de datos en producción) ---
_citas: set[tuple[str, str]] = set()
_lock = threading.Lock()


def consultar_catalogo(servicio: Optional[str] = None):
    """Devuelve los servicios y precios de la clínica.

    Args:
        servicio: Nombre (o parte del nombre) del servicio. Si se omite, devuelve todos.
    """
    if servicio:
        coincidencias = [
            s for s in catalogo["servicios"]
            if servicio.lower() in s["nombre"].lower()
        ]
        return coincidencias or "Servicio no encontrado."
    return catalogo["servicios"]


def ver_horarios():
    """Devuelve los horarios disponibles para citas."""
    return catalogo["horarios_disponibles"]


def agendar_cita(nombre: str, fecha: str, hora: str):
    """Agenda una cita. Solo llamar cuando el usuario haya dado nombre, fecha y hora.

    Args:
        nombre: Nombre completo del paciente.
        fecha: Fecha en formato AAAA-MM-DD.
        hora: Hora exacta de la lista de horarios disponibles.
    """
    # 1. Validar que la fecha y hora existan en el catálogo
    cita_valida = False
    for h in catalogo["horarios_disponibles"]:
        if h["fecha"] == fecha and h["hora"] == hora:
            cita_valida = True
            break

    if not cita_valida:
        return f"Error: la fecha {fecha} a las {hora} no está disponible. Horarios válidos: {catalogo['horarios_disponibles']}"

    # 2. Validar que no esté doblemente reservada
    with _lock:
        if (fecha, hora) in _citas:
            return "Error: ese horario ya está ocupado. Ofrece otro al paciente."
        _citas.add((fecha, hora))

    return f"Cita confirmada para {nombre} el {fecha} a las {hora}."


def crear_chat():
    return client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=(
                "Eres un asistente virtual amable de una clínica dental. "
                "Respondes preguntas sobre precios y agendas citas. "
                f"Hoy es {date.today().isoformat()}. "
                "Usa SOLO la información de las herramientas: nunca inventes precios, "
                "servicios ni horarios. No des consejos médicos. "
                "Para agendar, pide nombre, fecha y hora. Sé breve y profesional."
            ),
            tools=[consultar_catalogo, ver_horarios, agendar_cita],
        ),
    )


# session_id -> chat (en memoria; usa Redis si tendrás varios workers)
sesiones: dict = {}


class MensajeUsuario(BaseModel):
    texto: str = Field(min_length=1, max_length=1000)
    session_id: Optional[str] = None


class RespuestaChat(BaseModel):
    respuesta: str
    session_id: str


@app.post("/chat", response_model=RespuestaChat)
def chat_con_agente(mensaje: MensajeUsuario):
    sid = mensaje.session_id or str(uuid.uuid4())
    chat = sesiones.get(sid)
    if chat is None:
        chat = sesiones[sid] = crear_chat()
    try:
        response = chat.send_message(mensaje.texto)
    except errors.APIError as e:
        logger.exception("Error de Gemini")
        status = 503 if e.code in (429, 503, 504) else 502
        raise HTTPException(status_code=status, detail="El asistente está ocupado, intenta de nuevo en unos segundos.")

    texto = response.text or "Disculpa, no pude procesar eso. ¿Puedes reformularlo?"
    return {"respuesta": texto, "session_id": sid}