"""The five LangGraph tools used by the HCP CRM agent.

1. log_interaction      - capture a free-text interaction summary, extract
                          structured entities with the LLM, and persist it.
2. edit_interaction     - modify an already-logged interaction in natural language.
3. search_hcp           - look up HCP profiles in the CRM database.
4. get_interaction_history - retrieve and summarize past interactions for an HCP.
5. schedule_follow_up   - create a follow-up task/reminder for an HCP.
"""
import json
from datetime import date as date_cls

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool

from .. import crud
from ..database import SessionLocal
from .llm import extract_json, get_llm

INTERACTION_FIELDS = (
    "hcp_name, interaction_type (Meeting/Call/Email/Conference), date (YYYY-MM-DD), "
    "time (HH:MM), attendees, topics, materials_shared, samples_distributed, "
    "sentiment (Positive/Neutral/Negative), outcomes, follow_up_actions"
)

EXTRACTION_PROMPT = f"""You are an entity-extraction engine for a pharma CRM.
Extract structured data from the sales rep's interaction summary.
Return ONLY a JSON object with these keys (use "" for anything not mentioned):
{{{{"hcp_name": "", "interaction_type": "Meeting", "date": "", "time": "", "attendees": "", "topics": "", "materials_shared": "", "samples_distributed": "", "sentiment": "Neutral", "outcomes": "", "follow_up_actions": ""}}}}
Rules:
- hcp_name: the doctor/HCP mentioned (e.g. "Dr. Smith").
- sentiment: infer Positive, Neutral or Negative from the tone of the HCP.
- topics: short phrase of what was discussed (e.g. "Product X efficacy").
- materials_shared / samples_distributed: comma-separated item names.
- Today's date is {{today}} — use it if the rep says "today".
Return JSON only, no commentary."""


def _extract_entities(summary: str) -> dict:
    """Use the LLM to turn free text into structured interaction fields."""
    messages = [
        SystemMessage(content=EXTRACTION_PROMPT.format(today=date_cls.today().isoformat())),
        HumanMessage(content=summary),
    ]
    try:
        response = get_llm().invoke(messages)
    except Exception:
        response = get_llm(fallback=True).invoke(messages)
    data = extract_json(response.content)
    defaults = {
        "hcp_name": "", "interaction_type": "Meeting", "date": "", "time": "",
        "attendees": "", "topics": "", "materials_shared": "",
        "samples_distributed": "", "sentiment": "Neutral", "outcomes": "",
        "follow_up_actions": "",
    }
    return {k: str(data.get(k, v) or v) for k, v in defaults.items()}


@tool
def log_interaction(summary: str) -> str:
    """Log a new HCP interaction from the rep's free-text summary. Use this when
    the rep describes a meeting/call they had, e.g. "Met Dr. Smith today,
    discussed Product X efficacy, positive sentiment, shared brochures".
    The tool extracts structured fields (HCP name, date, sentiment, materials...)
    and saves the interaction to the CRM database."""
    fields = _extract_entities(summary)
    if not fields["hcp_name"].strip():
        return json.dumps({
            "status": "error",
            "message": ("Could not identify the HCP in that summary. Ask the rep "
                        "which doctor/HCP this interaction was with, then log again."),
        })
    if not fields["date"]:
        fields["date"] = date_cls.today().isoformat()
    fields["raw_summary"] = summary
    db = SessionLocal()
    try:
        interaction = crud.create_interaction(db, fields)
        fields.pop("raw_summary")
        return json.dumps({
            "status": "success",
            "action": "logged",
            "interaction_id": interaction.id,
            "interaction": fields,
        })
    finally:
        db.close()


@tool
def edit_interaction(instruction: str, interaction_id: int = 0, hcp_name: str = "") -> str:
    """Edit an already-logged interaction. Use this when the rep wants to change
    or correct something, e.g. "change the sentiment of the Dr. Smith interaction
    to negative" or "update the time to 3pm". Pass the rep's request as
    `instruction`; optionally pass `interaction_id` or `hcp_name` to pick the
    record (otherwise the most recent interaction is edited)."""
    db = SessionLocal()
    try:
        interaction = (
            crud.get_interaction(db, interaction_id) if interaction_id
            else crud.get_latest_interaction(db, hcp_name)
        )
        if not interaction:
            return json.dumps({"status": "error",
                               "message": "No matching interaction found to edit."})

        current = {
            "hcp_name": interaction.hcp_name,
            "interaction_type": interaction.interaction_type,
            "date": interaction.date, "time": interaction.time,
            "attendees": interaction.attendees, "topics": interaction.topics,
            "materials_shared": interaction.materials_shared,
            "samples_distributed": interaction.samples_distributed,
            "sentiment": interaction.sentiment, "outcomes": interaction.outcomes,
            "follow_up_actions": interaction.follow_up_actions,
        }
        prompt = [
            SystemMessage(content=(
                "You update CRM interaction records. Given the current record and an "
                "edit request, return ONLY a JSON object containing just the fields "
                f"that must change (valid fields: {INTERACTION_FIELDS}). "
                "Do not include unchanged fields."
            )),
            HumanMessage(content=f"Current record:\n{json.dumps(current)}\n\nEdit request:\n{instruction}"),
        ]
        try:
            response = get_llm().invoke(prompt)
        except Exception:
            response = get_llm(fallback=True).invoke(prompt)
        updates = extract_json(response.content)
        if not updates:
            return json.dumps({"status": "error",
                               "message": "Could not understand which fields to update."})

        updated = crud.update_interaction(db, interaction.id, updates)
        current.update({k: v for k, v in updates.items() if k in current})
        return json.dumps({
            "status": "success",
            "action": "edited",
            "interaction_id": updated.id,
            "changed_fields": updates,
            "interaction": current,
        })
    finally:
        db.close()


@tool
def search_hcp(query: str) -> str:
    """Search the CRM database for HCP (doctor) profiles by name. Use this when
    the rep asks about a doctor, e.g. "who is Dr. Smith" or "find cardiologists
    named Sharma". Returns name, specialty, hospital and city."""
    db = SessionLocal()
    try:
        hcps = crud.search_hcps(db, query)
        if not hcps:
            return json.dumps({"status": "empty",
                               "message": f"No HCP found matching '{query}'."})
        return json.dumps({
            "status": "success",
            "results": [
                {"id": h.id, "name": h.name, "specialty": h.specialty,
                 "hospital": h.hospital, "city": h.city}
                for h in hcps
            ],
        })
    finally:
        db.close()


@tool
def get_interaction_history(hcp_name: str, limit: int = 5) -> str:
    """Retrieve the most recent logged interactions for an HCP. Use this when the
    rep asks things like "show my last meetings with Dr. Smith" or "what did we
    discuss with Dr. Patel last time"."""
    db = SessionLocal()
    try:
        interactions = crud.list_interactions(db, hcp_name, limit)
        if not interactions:
            return json.dumps({"status": "empty",
                               "message": f"No interactions logged yet for '{hcp_name}'."})
        return json.dumps({
            "status": "success",
            "history": [
                {"id": i.id, "hcp_name": i.hcp_name, "type": i.interaction_type,
                 "date": i.date, "topics": i.topics, "sentiment": i.sentiment,
                 "outcomes": i.outcomes}
                for i in interactions
            ],
        })
    finally:
        db.close()


@tool
def schedule_follow_up(hcp_name: str, due_date: str, note: str = "") -> str:
    """Schedule a follow-up task/reminder with an HCP. Use this when the rep says
    things like "schedule a follow-up with Dr. Smith next Friday" or accepts the
    agent's suggestion to book a follow-up. `due_date` should be YYYY-MM-DD."""
    db = SessionLocal()
    try:
        latest = crud.get_latest_interaction(db, hcp_name)
        follow_up = crud.create_follow_up(
            db, hcp_name=hcp_name, due_date=due_date, note=note,
            interaction_id=latest.id if latest else None,
        )
        return json.dumps({
            "status": "success",
            "action": "follow_up_scheduled",
            "follow_up": {"id": follow_up.id, "hcp_name": hcp_name,
                          "due_date": due_date, "note": note},
        })
    finally:
        db.close()


TOOLS = [log_interaction, edit_interaction, search_hcp,
         get_interaction_history, schedule_follow_up]
