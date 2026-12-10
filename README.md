# AI Sales Agent / Appointment API

## Description
A FastAPI-based AI Agent that acts as a virtual sales assistant for a dental clinic. It uses Google Gemini to understand natural language, consult a JSON catalog of services, check available schedules, and book appointments with memory (session-based).

## Features
- **Natural Language Processing:** Understands customer queries (prices, services).
- **Tool Calling (Function Calling):** The AI autonomously decides when to query the catalog or book an appointment.
- **Session Memory:** Remembers the conversation context using a `session_id`.
- **Double-booking Prevention:** Validates that the requested time slot is available and not already booked.
- **Error Handling:** Gracefully handles API timeouts and busy servers with retry logic.

## How to run
1. Clone the repository:
   ```bash
   git clone https://github.com/abrilanalucia/agente-ia-ventas.git
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a .env file in the root directory and add your API key:
   ```text
   GEMINI_API_KEY=your_google_gemini_api_key_here
   ```
4. Run the server:
   ```bash
   uvicorn main:app --reload
   ```
5. Open your browser at http://127.0.0.1:8000/docs to test the endpoints interactively.

## Architecture
- `main.py`: FastAPI app, AI configuration, and tool definitions.
- `catalogo.json`: Mock database with services and available schedules.
- **AI Tools:**
  - `consultar_catalogo`: Queries prices based on a service name.
  - `ver_horarios`: Returns available time slots.
  - `agendar_cita`: Validates and books an appointment.

## Usage Example
Send a POST request to `/chat`:
```json
{
  "texto": "Hola, ¿cuánto cuesta la limpieza dental?"
}
```
The agent will respond with the price using the tool. To continue the conversation, include the returned `session_id` in the next request.

## Screenshots

### API Documentation (Swagger UI)
![API Docs](screenshot.png)

### Agent Chat (Booking Confirmation)
![Chat Response](screenshot2.png)