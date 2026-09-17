from __future__ import annotations

import json
import os
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

load_dotenv()

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.messages import HumanMessage
except Exception:  # pragma: no cover - optional dependency for local AI mode
    ChatGoogleGenerativeAI = None
    HumanMessage = None

from tools.flight_tool import search_flights
from tools.tavily_tool import tavily_search

DB_PATH = Path(os.getenv("TRIPMIND_DB_PATH", Path(__file__).resolve().parent / "tripmind.db"))


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS trips (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL,
            travel_dates TEXT,
            duration_days INTEGER NOT NULL,
            travelers INTEGER NOT NULL,
            interests TEXT,
            budget TEXT,
            style TEXT,
            summary TEXT,
            highlights TEXT,
            itinerary TEXT,
            flight_snapshot TEXT,
            research_notes TEXT,
            hotels TEXT,
            agent_state TEXT,
            research_progress TEXT,
            real_spots TEXT,
            trip_tips TEXT,
            smart_route TEXT,
            created_at TEXT NOT NULL
        )
        """
    )

    columns = [row[1] for row in conn.execute("PRAGMA table_info(trips)").fetchall()]
    for column_name, default_sql in [
        ("agent_state", "TEXT"),
        ("research_progress", "TEXT"),
        ("real_spots", "TEXT"),
        ("trip_tips", "TEXT"),
        ("smart_route", "TEXT"),
    ]:
        if column_name not in columns:
            conn.execute(f"ALTER TABLE trips ADD COLUMN {column_name} {default_sql}")

    conn.commit()
    conn.close()


init_db()


@dataclass
class TripPlanRequest:
    destination: str
    origin: str = "Dhaka"
    travel_dates: str = "Flexible"
    duration_days: int = 5
    travelers: int = 2
    interests: str = "culture, food, nature"
    budget: str = "mid-range"
    style: str = "balanced"

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "TripPlanRequest":
        return cls(
            destination=str(payload.get("destination", "")).strip(),
            origin=str(payload.get("origin", "Dhaka")).strip() or "Dhaka",
            travel_dates=str(payload.get("travel_dates", "Flexible")).strip() or "Flexible",
            duration_days=int(payload.get("duration_days") or 5),
            travelers=int(payload.get("travelers") or 2),
            interests=str(payload.get("interests", "culture, food, nature")).strip(),
            budget=str(payload.get("budget", "mid-range")).strip() or "mid-range",
            style=str(payload.get("style", "balanced")).strip() or "balanced",
        )


class TripPlannerService:
    def __init__(self) -> None:
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.llm = None
        if self.gemini_api_key and ChatGoogleGenerativeAI is not None:
            self.llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", api_key=self.gemini_api_key)

    def build_trip_plan(self, request: TripPlanRequest) -> Dict[str, Any]:
        if not request.destination:
            raise ValueError("A destination is required to build a trip plan.")

        destination = request.destination.strip()
        origin = request.origin.strip() or "Dhaka"
        duration = max(2, min(int(request.duration_days or 5), 14))
        interests = request.interests or "culture, food, nature"

        flight_query = f"flights from {origin} to {destination}"
        flight_snapshot = search_flights(flight_query, limit=3)

        research_query = (
            f"Best activities, food spots, and neighborhoods in {destination} "
            f"for {interests} in a {duration}-day trip"
        )
        research_notes = tavily_search(research_query) if os.getenv("TAVILY_API_KEY") else (
            "Live web research is currently unavailable because TAVILY_API_KEY is not configured. "
            "A curated local itinerary is still ready for the user."
        )

        itinerary = self._build_itinerary(destination, duration, interests, request.style)
        highlights = self._build_highlights(destination, interests, request.budget)
        real_spots = self._build_real_spots(destination, interests, request.style)
        hotels = self._build_hotel_recommendations(destination, request.budget)
        trip_tips = self._build_trip_tips(destination, origin, request.budget, request.style, duration)
        smart_route = self._build_smart_route(destination, origin, request.style, duration)
        summary = self._compose_summary(destination, origin, request, itinerary)

        if self.llm is not None and HumanMessage is not None:
            try:
                ai_response = self.llm.invoke(
                    [
                        HumanMessage(
                            content=(
                                f"You are a premium travel planner. Write a warm, polished summary for a trip from {origin} to {destination}. "
                                f"Duration: {duration} days. Travelers: {request.travelers}. Budget: {request.budget}. "
                                f"Interests: {interests}. Style: {request.style}. "
                                f"Include a motivating travel tone and keep it under 120 words."
                            )
                        )
                    ]
                )
                summary = str(ai_response.content).strip() or summary
            except Exception:
                pass

        research_progress = {
            "current": 4,
            "target": 5,
            "percent": 80,
            "label": "Researching route, stays, and must-see places",
        }

        plan = {
            "title": f"{destination} trip plan",
            "summary": summary,
            "destination": destination,
            "origin": origin,
            "travel_dates": request.travel_dates,
            "duration_days": duration,
            "travelers": request.travelers,
            "budget": request.budget,
            "style": request.style,
            "highlights": highlights,
            "itinerary": itinerary,
            "flight_snapshot": flight_snapshot,
            "research_notes": research_notes,
            "hotel_recommendations": hotels,
            "real_spots": real_spots,
            "trip_tips": trip_tips,
            "smart_route": smart_route,
            "research_progress": research_progress,
            "agent_state": "Finalizing the best route, real experiences, and stay strategy",
            "status": "ready",
        }
        return plan

    def _build_highlights(self, destination: str, interests: str, budget: str) -> List[str]:
        interests_text = interests.lower()
        highlight_list = [
            f"A {budget} travel rhythm tailored for {destination}",
            f"Priority experiences centered on {interests}",
            "Balanced pacing with enough downtime to enjoy each stop",
        ]

        if "food" in interests_text:
            highlight_list.append(f"Curated food stops and local specialties in {destination}")
        if "culture" in interests_text:
            highlight_list.append("Historic neighborhoods and local stories woven into the plan")
        if "nature" in interests_text or "beach" in interests_text or "hike" in interests_text:
            highlight_list.append("Nature and scenic breaks built into the route")

        return highlight_list[:4]

    def _build_itinerary(self, destination: str, duration: int, interests: str, style: str) -> List[Dict[str, Any]]:
        itinerary: List[Dict[str, Any]] = []
        base_activities = [
            "Arrival and neighborhood orientation",
            "Signature local experiences",
            "Cultural or scenic highlights",
            "Leisure and exploration time",
            "Sunset or evening activity",
        ]

        for day in range(1, duration + 1):
            if day == 1:
                title = "Arrival and settle-in day"
                activities = [
                    f"Check in and explore the best central area in {destination}",
                    "Have a relaxed evening meal and adjust to the local pace",
                ]
            elif day == duration:
                title = "Last-day memories and flexible wrap-up"
                activities = [
                    f"Visit a signature landmark or favorite neighborhood in {destination}",
                    "Shop for local gifts, enjoy a final meal, and prepare for departure",
                ]
            else:
                title = f"Day {day}: immersive {style} exploration"
                activities = [
                    base_activities[(day - 1) % len(base_activities)],
                    f"Build in time for {interests} based experiences and local discovery",
                ]

            itinerary.append({"day": day, "title": title, "activities": activities})

        return itinerary

    def _build_hotel_recommendations(self, destination: str, budget: str) -> List[Dict[str, str]]:
        budget_map = {
            "budget": {"price": "$$", "tag": "Smart value"},
            "mid-range": {"price": "$$$", "tag": "Best balance"},
            "luxury": {"price": "$$$$", "tag": "Premium comfort"},
        }
        level = budget_map.get(str(budget).lower(), budget_map["mid-range"])

        destination_key = destination.strip().lower()
        area_map = {
            "japan": [
                {"name": "Shibuya Excel Hotel Tokyu", "area": "Shibuya, Tokyo", "price": level["price"], "tag": level["tag"]},
                {"name": "Hotel Granvia Kyoto", "area": "Kyoto Station", "price": level["price"], "tag": "Excellent access"},
                {"name": "The Royal Park Hotel Iconic Osaka", "area": "Osaka", "price": level["price"], "tag": "Foodie base"},
            ],
            "paris": [
                {"name": "Hotel du Midi", "area": "Paris 14", "price": level["price"], "tag": level["tag"]},
                {"name": "Le Marais Hotel", "area": "Le Marais", "price": level["price"], "tag": "Walkable stay"},
                {"name": "Hôtel de l'Abbaye", "area": "Latin Quarter", "price": level["price"], "tag": "Historic charm"},
            ],
            "bangkok": [
                {"name": "Siam@Siam Design Hotel", "area": "Siam", "price": level["price"], "tag": level["tag"]},
                {"name": "The Quarter Hualamphong", "area": "Bangkok Old Town", "price": level["price"], "tag": "Best for transit"},
                {"name": "Ari Bangkok Hotel", "area": "Ari", "price": level["price"], "tag": "Local neighborhood charm"},
            ],
            "bali": [
                {"name": "The Uluwatu Surf Villas", "area": "Uluwatu", "price": level["price"], "tag": level["tag"]},
                {"name": "Canggu Surf Hostel", "area": "Canggu", "price": level["price"], "tag": "Beach lifestyle"},
                {"name": "Kubu Beach Club Hotel", "area": "Seminyak", "price": level["price"], "tag": "Sunset access"},
            ],
        }

        defaults = area_map.get(destination_key, [
            {"name": f"Harbor View Hotel {destination}", "area": "Old quarter", "price": level["price"], "tag": level["tag"]},
            {"name": f"Citylight Suites {destination}", "area": "Central district", "price": level["price"], "tag": "Walkable stay"},
            {"name": f"Skyline Retreat {destination}", "area": "Scenic neighborhood", "price": level["price"], "tag": "Great views"},
        ])
        return defaults[:3]

    def _build_real_spots(self, destination: str, interests: str, style: str) -> List[Dict[str, str]]:
        destination_key = destination.strip().lower()
        spots_map = {
            "japan": [
                {"name": "Tokyo", "area": "Shibuya, Asakusa, Ueno", "reason": "Best for energy, food, and classic neighborhoods."},
                {"name": "Kyoto", "area": "Gion & Higashiyama", "reason": "Perfect for temples, culture, and calm evening walks."},
                {"name": "Osaka", "area": "Dotonbori", "reason": "Great street food and nightlife if you want a fun, lively base."},
            ],
            "paris": [
                {"name": "Montmartre", "area": "Paris 18", "reason": "Art, vintage cafés, and unforgettable sunset views."},
                {"name": "Le Marais", "area": "Paris 4", "reason": "Walkable, stylish, and full of local dining spots."},
                {"name": "Seine riverside", "area": "Central Paris", "reason": "Ideal for a relaxed evening and iconic city views."},
            ],
            "bangkok": [
                {"name": "Siam Square", "area": "Bangkok", "reason": "Best connected, shopping, and food access."},
                {"name": "Old Town", "area": "Rattanakosin", "reason": "Historic temples, culture, and easy walking routes."},
                {"name": "Chao Phraya River", "area": "Bangkok riverside", "reason": "Great for sunset, boat rides, and a scenic evening."},
            ],
            "bali": [
                {"name": "Ubud", "area": "Central Bali", "reason": "Best for culture, rice terraces, and wellness experiences."},
                {"name": "Uluwatu", "area": "South Bali", "reason": "Amazing cliffs, beach sunsets, and surf energy."},
                {"name": "Seminyak", "area": "West Bali", "reason": "Great if you want cafés, beach clubs, and easy nightlife."},
            ],
        }

        default_spots = [
            {"name": f"Old Town {destination}", "area": "Historic center", "reason": "Good for culture, architecture, and the strongest travel atmosphere."},
            {"name": f"City Core {destination}", "area": "Best central district", "reason": "Ideal for nightlife, food, and a walkable base."},
            {"name": f"Scenic View {destination}", "area": "Nature or landmark edge", "reason": "Adds the signature view and short scenic escape you will remember."},
        ]
        return spots_map.get(destination_key, default_spots)[:3]

    def _build_trip_tips(self, destination: str, origin: str, budget: str, style: str, duration: int) -> List[str]:
        base_tips = [
            f"Stay close to the main transit hub in {destination} to cut travel time and keep the itinerary smooth.",
            f"Mix one iconic landmark with one local neighborhood each day so the trip feels both memorable and authentic.",
            "Book your first and last night near the airport or central station for easier movement and stress-free travel.",
        ]

        if "food" in style.lower() or "food" in destination.lower():
            base_tips.insert(1, "Plan one food-focused evening early in the trip so you can revisit your favorite neighborhood again.")
        if duration >= 6:
            base_tips.append("Use the longer stay to add one slower recovery day and one full-day day trip to keep the pace balanced.")
        if budget.lower() == "budget":
            base_tips.append("Use public transport, neighborhood guesthouses, and local markets to stretch the budget without losing the experience.")
        elif budget.lower() == "luxury":
            base_tips.append("Prioritize boutique stays with breakfast and a central location so you can spend more on experiences and less on transport.")
        else:
            base_tips.append("Choose a central base and spend extra on one standout activity instead of spreading the budget across too many mid-level add-ons.")

        return base_tips[:5]

    def _build_smart_route(self, destination: str, origin: str, style: str, duration: int) -> str:
        route_style = "balanced" if style == "balanced" else style
        return (
            f"Best route for a {duration}-day {route_style} trip: begin in a central base near transit, spend the first 2-3 days in the must-see core, then add one slower neighborhood day and finish with a memorable final-night experience in {destination}."
        )

    def _compose_summary(
        self,
        destination: str,
        origin: str,
        request: TripPlanRequest,
        itinerary: List[Dict[str, Any]],
    ) -> str:
        first_day = itinerary[0]["title"] if itinerary else "Arrival and overview"
        final_day = itinerary[-1]["title"] if itinerary else "Final day"
        return (
            f"This {request.duration_days}-day trip from {origin} to {destination} is designed around a "
            f"{request.style} pace with a focus on {request.interests}. The itinerary begins with "
            f"{first_day.lower()}, moves steadily through key experiences, and closes with {final_day.lower()}. "
            f"The plan keeps travel practical, memorable, and balanced for a {request.budget} budget."
        )


planner_service = TripPlannerService()


def create_trip_plan(payload: Dict[str, Any]) -> Dict[str, Any]:
    return planner_service.build_trip_plan(TripPlanRequest.from_dict(payload))


def _serialize_plan(plan: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": plan.get("id"),
        "title": plan.get("title", "Trip plan"),
        "summary": plan.get("summary", ""),
        "destination": plan.get("destination", ""),
        "origin": plan.get("origin", "Dhaka"),
        "travel_dates": plan.get("travel_dates", "Flexible"),
        "duration_days": plan.get("duration_days", 5),
        "travelers": plan.get("travelers", 2),
        "interests": plan.get("interests", "culture, food, nature"),
        "budget": plan.get("budget", "mid-range"),
        "style": plan.get("style", "balanced"),
        "highlights": plan.get("highlights", []),
        "itinerary": plan.get("itinerary", []),
        "flight_snapshot": plan.get("flight_snapshot", ""),
        "research_notes": plan.get("research_notes", ""),
        "hotel_recommendations": plan.get("hotel_recommendations", []),
        "real_spots": plan.get("real_spots", []),
        "trip_tips": plan.get("trip_tips", []),
        "smart_route": plan.get("smart_route", ""),
        "research_progress": plan.get("research_progress", {"current": 5, "target": 5, "percent": 100, "label": "Trip research complete"}),
        "agent_state": plan.get("agent_state", "Trip plan ready"),
        "status": plan.get("status", "ready"),
        "created_at": plan.get("created_at"),
    }


def save_trip(plan: Dict[str, Any]) -> Dict[str, Any]:
    clean_plan = _serialize_plan(plan)
    trip_id = clean_plan.get("id") or str(uuid.uuid4())
    created_at = clean_plan.get("created_at") or datetime.now(timezone.utc).isoformat()

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        INSERT INTO trips (id, title, origin, destination, travel_dates, duration_days, travelers,
        interests, budget, style, summary, highlights, itinerary, flight_snapshot, research_notes,
        hotels, agent_state, research_progress, real_spots, trip_tips, smart_route, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title=excluded.title,
            origin=excluded.origin,
            destination=excluded.destination,
            travel_dates=excluded.travel_dates,
            duration_days=excluded.duration_days,
            travelers=excluded.travelers,
            interests=excluded.interests,
            budget=excluded.budget,
            style=excluded.style,
            summary=excluded.summary,
            highlights=excluded.highlights,
            itinerary=excluded.itinerary,
            flight_snapshot=excluded.flight_snapshot,
            research_notes=excluded.research_notes,
            hotels=excluded.hotels,
            agent_state=excluded.agent_state,
            research_progress=excluded.research_progress,
            real_spots=excluded.real_spots,
            trip_tips=excluded.trip_tips,
            smart_route=excluded.smart_route,
            created_at=excluded.created_at
        """,
        (
            trip_id,
            clean_plan.get("title", "Trip plan"),
            clean_plan.get("origin", "Dhaka"),
            clean_plan.get("destination", ""),
            clean_plan.get("travel_dates", "Flexible"),
            clean_plan.get("duration_days", 5),
            clean_plan.get("travelers", 2),
            clean_plan.get("interests", "culture, food, nature"),
            clean_plan.get("budget", "mid-range"),
            clean_plan.get("style", "balanced"),
            clean_plan.get("summary", ""),
            json.dumps(clean_plan.get("highlights", [])),
            json.dumps(clean_plan.get("itinerary", [])),
            clean_plan.get("flight_snapshot", ""),
            clean_plan.get("research_notes", ""),
            json.dumps(clean_plan.get("hotel_recommendations", [])),
            clean_plan.get("agent_state", "Trip plan ready"),
            json.dumps(clean_plan.get("research_progress", {"current": 5, "target": 5, "percent": 100, "label": "Trip research complete"})),
            json.dumps(clean_plan.get("real_spots", [])),
            json.dumps(clean_plan.get("trip_tips", [])),
            clean_plan.get("smart_route", ""),
            created_at,
        ),
    )
    conn.commit()
    conn.close()

    clean_plan["id"] = trip_id
    clean_plan["created_at"] = created_at
    return clean_plan


def list_saved_trips() -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM trips ORDER BY created_at DESC"
    ).fetchall()
    conn.close()

    results: List[Dict[str, Any]] = []
    for row in rows:
        results.append({
            "id": row["id"],
            "title": row["title"],
            "origin": row["origin"],
            "destination": row["destination"],
            "travel_dates": row["travel_dates"],
            "duration_days": row["duration_days"],
            "travelers": row["travelers"],
            "interests": row["interests"],
            "budget": row["budget"],
            "style": row["style"],
            "summary": row["summary"],
            "highlights": json.loads(row["highlights"] or "[]"),
            "itinerary": json.loads(row["itinerary"] or "[]"),
            "flight_snapshot": row["flight_snapshot"],
            "research_notes": row["research_notes"],
            "hotel_recommendations": json.loads(row["hotels"] or "[]"),
            "real_spots": json.loads(row["real_spots"] or "[]"),
            "trip_tips": json.loads(row["trip_tips"] or "[]"),
            "smart_route": row["smart_route"],
            "research_progress": json.loads(row["research_progress"] or '{"current": 5, "target": 5, "percent": 100, "label": "Trip research complete"}'),
            "agent_state": row["agent_state"],
            "created_at": row["created_at"],
            "status": "ready",
        })
    return results


def get_saved_trip(trip_id: str) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM trips WHERE id = ?", (trip_id,)).fetchone()
    conn.close()

    if row is None:
        return None

    return {
        "id": row["id"],
        "title": row["title"],
        "origin": row["origin"],
        "destination": row["destination"],
        "travel_dates": row["travel_dates"],
        "duration_days": row["duration_days"],
        "travelers": row["travelers"],
        "interests": row["interests"],
        "budget": row["budget"],
        "style": row["style"],
        "summary": row["summary"],
        "highlights": json.loads(row["highlights"] or "[]"),
        "itinerary": json.loads(row["itinerary"] or "[]"),
        "flight_snapshot": row["flight_snapshot"],
        "research_notes": row["research_notes"],
        "hotel_recommendations": json.loads(row["hotels"] or "[]"),
        "real_spots": json.loads(row["real_spots"] or "[]"),
        "trip_tips": json.loads(row["trip_tips"] or "[]"),
        "smart_route": row["smart_route"],
        "research_progress": json.loads(row["research_progress"] or '{"current": 5, "target": 5, "percent": 100, "label": "Trip research complete"}'),
        "agent_state": row["agent_state"],
        "created_at": row["created_at"],
        "status": "ready",
    }


def delete_saved_trip(trip_id: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("DELETE FROM trips WHERE id = ?", (trip_id,))
    conn.commit()
    conn.close()
    return cursor.rowcount > 0
