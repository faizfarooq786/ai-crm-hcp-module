# AI-First CRM — HCP Module: Log Interaction Screen

An AI-first Customer Relationship Management (CRM) module for **life-science field representatives** to log their interactions with **Healthcare Professionals (HCPs)** — either through a **structured form** or a **conversational AI chat assistant** powered by a **LangGraph agent** running on **Groq LLMs**.

![Tech](https://img.shields.io/badge/Frontend-React%20%2B%20Redux-61dafb) ![Tech](https://img.shields.io/badge/Backend-FastAPI-009688) ![Tech](https://img.shields.io/badge/Agent-LangGraph-1c3c3c) ![Tech](https://img.shields.io/badge/LLM-Groq%20gemma2--9b--it-f55036)

---

## ✨ What it does

The **Log Interaction Screen** gives a field rep two equivalent ways to log an HCP interaction:

1. **Structured form** — HCP name (with autocomplete from the CRM database), interaction type, date/time, attendees, topics discussed, materials shared, samples distributed, observed/inferred HCP sentiment, outcomes, and follow-up actions.
2. **Conversational chat** — the rep simply types, e.g.:

   > *"Today I met with Dr. Smith and discussed Product X efficacy. The sentiment was positive, and I shared the brochures."*

   The LangGraph agent extracts the entities (HCP name, topic, sentiment, materials…), **saves the interaction to the database**, and **auto-populates the form on the left in real time** so the rep can review/adjust before finalizing.

The rep can also ask the assistant to *edit* a logged entry, *search* an HCP profile, *recall* interaction history, or *schedule* a follow-up — all in natural language.

---

## 🧠 The LangGraph Agent

### Role of the agent

The agent is the **conversational brain** of the Log Interaction screen. It sits behind `POST /api/chat` and, for every rep message, decides **whether to answer directly or invoke one of its CRM tools**. LangGraph manages this as a state machine:

```
START ──► agent (Groq LLM + bound tools)
              │
              ├── tool call needed? ──► tools (ToolNode) ──► back to agent
              │
              └── plain answer ──► END
```

- The **`agent` node** is `gemma2-9b-it` (via `langchain-groq`) with all five tools bound. If the small model emits a malformed tool call or the model is unavailable, it automatically **falls back to `llama-3.3-70b-versatile`** (both permitted by the task brief).
- The **`tools` node** (LangGraph's prebuilt `ToolNode`) executes whichever tool the LLM selected and feeds the JSON result back into the conversation.
- A **checkpointer (`MemorySaver`)** keyed by `session_id` gives every chat session persistent multi-turn memory — so "change *that* interaction's time to 3pm" works.

### The 5 tools

| # | Tool | What it does |
|---|------|--------------|
| 1 | **`log_interaction`** | Takes the rep's free-text summary, runs an **LLM entity-extraction pass** (HCP name, type, date, time, attendees, topics, materials, samples, sentiment, outcomes, follow-ups), persists the interaction to SQL, and returns the structured record — which the UI uses to auto-fill the form. |
| 2 | **`edit_interaction`** | Modifies a logged interaction from a natural-language instruction ("change the sentiment to negative", "set the time to 3pm"). The LLM diffs the instruction against the current record and returns **only the changed fields**, which are applied to the database row. Targets a record by ID, HCP name, or defaults to the most recent one. |
| 3 | **`search_hcp`** | Looks up HCP profiles (name, specialty, hospital, city) in the CRM database — "who is Dr. Patel?". |
| 4 | **`get_interaction_history`** | Retrieves the most recent logged interactions for an HCP — "what did we discuss with Dr. Smith last time?". |
| 5 | **`schedule_follow_up`** | Creates a follow-up task/reminder (HCP, due date, note), linked to the latest interaction with that HCP — "schedule a follow-up with Dr. Smith next Friday". |

---

## 🏗 Architecture

```
Assignment_Agent/
├── backend/
│   ├── requirements.txt
│   ├── .env.example              # GROQ_API_KEY, models, DATABASE_URL
│   └── app/
│       ├── main.py               # FastAPI app + REST & chat endpoints
│       ├── config.py             # environment settings
│       ├── database.py           # SQLAlchemy engine/session
│       ├── models.py             # HCP, Interaction, FollowUp tables
│       ├── schemas.py            # Pydantic request/response models
│       ├── crud.py               # database operations
│       ├── seed.py               # sample HCP profiles
│       └── agent/
│           ├── llm.py            # Groq LLM factory (+ JSON parsing helper)
│           ├── tools.py          # the 5 LangGraph tools
│           └── graph.py          # StateGraph: agent ⇄ tools loop + memory
└── frontend/
    ├── index.html                # Google Inter font
    └── src/
        ├── main.jsx / App.jsx
        ├── api.js                # fetch wrapper for the backend
        ├── store/                # Redux Toolkit
        │   ├── formSlice.js      # form state + AI auto-populate action
        │   ├── chatSlice.js      # chat messages + sendChatMessage thunk
        │   └── interactionsSlice.js
        └── components/
            ├── InteractionForm.jsx   # structured form (left panel)
            ├── ChatPanel.jsx         # AI Assistant chat (right panel)
            └── InteractionList.jsx   # recent interactions + edit
```

**Chat → Form sync:** when the agent runs `log_interaction`/`edit_interaction`, the backend returns the extracted record as `form_data` in the chat response; the `sendChatMessage` thunk dispatches `populateForm`, and Redux updates the form fields instantly.

### API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/chat` | Conversational logging via the LangGraph agent |
| `GET/POST` | `/api/interactions` | List / create interactions (structured form path) |
| `PUT` | `/api/interactions/{id}` | Update an interaction |
| `GET` | `/api/hcps?search=` | HCP autocomplete/search |
| `GET` | `/api/followups` | List scheduled follow-ups |

---

## 🚀 Getting started

### Prerequisites
- Python 3.11+, Node.js 18+
- A free Groq API key → create one at **https://console.groq.com/keys**

### 1. Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate        # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # then put your GROQ_API_KEY in .env
uvicorn app.main:app --reload --port 8000
```

> If PowerShell blocks the activate script ("running scripts is disabled"), run
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.

API docs: http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** (Vite proxies `/api` to the backend automatically).

### 3. Database

By default the app uses SQLite (`hcp_crm.db`, zero setup) so it runs out of the box. To use **PostgreSQL** or **MySQL**, set `DATABASE_URL` in `backend/.env`:

```env
# PostgreSQL (pip install "psycopg[binary]")
DATABASE_URL=postgresql+psycopg://postgres:password@localhost:5432/hcp_crm
# MySQL (pip install pymysql)
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/hcp_crm
```

Tables are created and sample HCPs seeded automatically on startup.

---

## 🎬 Demo script (all 5 tools)

Type these in the AI Assistant chat:

1. **log_interaction** — *"Today I met with Dr. Smith and discussed Product X efficacy. The sentiment was positive, and I shared the brochures."* → interaction saved + form auto-populates.
2. **edit_interaction** — *"Actually, change the sentiment of that interaction to neutral and set the time to 3 PM."* → record updated + form refreshes.
3. **search_hcp** — *"Who is Dr. Patel?"* → returns specialty/hospital/city from the CRM.
4. **get_interaction_history** — *"Show me my recent interactions with Dr. Smith."* → summarized history.
5. **schedule_follow_up** — *"Schedule a follow-up meeting with Dr. Smith on 2026-07-28 to present the Phase III data."* → follow-up task created.

---

## 🔒 Notes & design decisions

- **Model choice** — the task brief specifies `gemma2-9b-it`, but Groq has **decommissioned** that model (it no longer appears in `/v1/models`). The brief explicitly allows `llama-3.3-70b-versatile`, so that is the configured default (`GROQ_MODEL` in `.env`). The agent also has a retry chain (primary → fallback → fallback with temperature) to recover from Groq's occasional `tool_use_failed` generations, and degrades to a polite ask-again message instead of a 5xx if all attempts fail.
- **Sessions** — each browser session gets a random `session_id`, giving the agent isolated multi-turn memory per rep.
- **Compliance-minded UX** — "Summarize from Voice Note" is gated behind explicit consent (roadmap), and sentiment is *observed/inferred*, never fabricated: the agent only stores what it extracted from the rep's own words.
- **Zero human-written code** — this project was generated entirely with an AI coding assistant, per the task guidelines.
