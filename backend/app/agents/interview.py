"""Conversational interview: extracts CarPreferences from free text.

Enhanced extraction paths:
- Groq API (llama-3.3-70b-versatile) when GROQ_API_KEY is set.
- Anthropic Messages API when ANTHROPIC_API_KEY is set.
- Deterministic keyword/regex fallback handling Indian currency (Lakh, Crore, K) and short passenger inputs.
"""
from __future__ import annotations

import json
import os
import re
from typing import Optional

from app.models.schemas import CarPreferences

CATEGORIES = [
    "Hatchback", "Sedan", "SUV", "Luxury Sedan", "Luxury SUV",
    "Sports", "Electric", "Hybrid", "MPV", "Off-road",
]
BRANDS = [
    "BMW", "Mercedes-Benz", "Mercedes", "Audi", "Toyota", "Honda", "Hyundai",
    "Kia", "Tata", "Mahindra", "Volvo", "Lexus", "Jeep", "Volkswagen", "Skoda", "MG",
    "Maruti Suzuki", "Maruti", "Renault", "Nissan", "Citroen", "Land Rover",
    "Porsche", "Mini", "BYD", "Ford", "Isuzu", "Jaguar", "Genesis", "Cadillac",
    "Infiniti", "Chevrolet",
]
LOCATIONS = ["Delhi", "Mumbai", "Bengaluru", "Bangalore", "Pune", "Hyderabad",
             "Chennai", "Kolkata", "Gurugram", "Gurgaon", "Noida", "Ahmedabad"]
FUELS = ["Petrol", "Diesel", "Electric", "Hybrid", "CNG"]

QUESTION_TEXT = {
    "intent": "Are you looking to buy or rent?",
    "category": "What type of car are you after — hatchback, sedan, SUV, luxury, sports, electric, hybrid, MPV, or off-road?",
    "budget_max": "What's your approximate budget?",
    "passengers": "How many passengers should it seat?",
    "location": "Which city is this for?",
    "target_date": "What date do you need it from?",
    "rental_duration_days": "How many days will you need the rental for?",
}


def next_missing_question(prefs: CarPreferences, conversation: list[dict] = None) -> Optional[str]:
    missing = prefs.missing_required_fields()
    if not missing:
        return None
    
    target_field = missing[0]
    default_q = QUESTION_TEXT.get(target_field, f"Could you tell me your {target_field.replace('_', ' ')}?")
    
    api_key = os.environ.get("GROQ_API_KEY")
    if api_key:
        try:
            import httpx
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            prompt = (
                "You are a friendly, natural AI car matchmaker assistant in India. "
                "The user is looking for a car. Current preferences captured so far:\n"
                f"{prefs.model_dump_json(exclude_none=True)}\n\n"
                f"The next missing requirement needed is: '{target_field}'. "
                "Ask the user for this missing requirement in a warm, natural, conversational tone (English or friendly Hinglish if appropriate). "
                "Acknowledge what was captured if relevant. "
                "Keep it short (1-2 sentences). Do not use JSON or placeholders."
            )
            payload = {
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.6,
                "max_tokens": 150
            }
            r = httpx.post(url, headers=headers, json=payload, timeout=4.0)
            if r.status_code == 200:
                q_text = r.json()["choices"][0]["message"]["content"].strip().strip('"')
                if q_text:
                    return q_text
        except Exception:
            pass

    return default_q


def _parse_budget_amount(text: str, missing_field: Optional[str] = None) -> Optional[float]:
    text_l = text.lower()
    
    # 1. Crore pattern: 1.5 crore, 2 cr, 1.5Cr
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:crores?|cr)\b", text_l)
    if m:
        return float(m.group(1)) * 10_000_000

    # 2. Lakh pattern: 20 lakh, 20 lakhs, 20 lac, 20 lacs, 20l, 20 L, 20L
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakhs?|lacs?|l)\b", text_l)
    if m:
        return float(m.group(1)) * 100_000

    # 3. Thousand / K pattern: 50k, 50 k, 50 thousand
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:thousand|k)\b", text_l)
    if m:
        return float(m.group(1)) * 1_000

    # 4. Explicit rupees or currency pattern: ₹20,00,000 or Rs 2000000 or budget 2000000
    m = re.search(r"(?:₹|rs\.?|inr|budget)\s?([\d,]+)", text_l)
    if m:
        try:
            return float(m.group(1).replace(",", ""))
        except ValueError:
            pass

    # 5. Generic numbers >= 500 if missing field is budget_max or user typed brief input
    if missing_field == "budget_max" or "budget" in text_l or len(text_l.strip().split()) <= 3:
        m = re.search(r"\b(\d{4,})\b", text_l)
        if m:
            return float(m.group(1))
        # If user typed just numbers e.g. "2000000" or "7000"
        m = re.search(r"\b(\d+)\b", text_l)
        if m:
            val = float(m.group(1))
            if val >= 500:
                return val

    return None


def _parse_passengers(text: str, missing_field: Optional[str] = None) -> Optional[int]:
    text_l = text.lower()
    
    # 1. Pattern: "4 passenger", "4 passengers", "4 people", "4 person", "4 seater", "4 pax", "4 members"
    m = re.search(r"(\d+)\s*(?:passengers?|people|persons?|seaters?|pax|members?)", text_l)
    if m:
        val = int(m.group(1))
        if 1 <= val <= 20:
            return val

    # 2. Word numbers: "four people", "we are four"
    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
    for w, n in words.items():
        if f"{w} passenger" in text_l or f"{w} people" in text_l or f"{w} person" in text_l or f"we are {w}" in text_l:
            return n

    # 3. If missing field is passengers or short response like "4", "4 passenger", "only 4", "for 4"
    if missing_field == "passengers" or any(k in text_l for k in ("passenger", "people", "seater", "pax", "person", "seat")) or len(text_l.strip().split()) <= 3:
        m = re.search(r"\b(\d+)\b", text_l)
        if m:
            val = int(m.group(1))
            if 1 <= val <= 20:
                return val
        for w, n in words.items():
            if w in text_l.split():
                return n

    return None


def _deterministic_extract(message: str, prefs: CarPreferences) -> CarPreferences:
    text = message.lower()
    updated = prefs.model_copy(deep=True)
    missing = prefs.missing_required_fields()
    first_missing = missing[0] if missing else None

    if updated.intent is None:
        if any(k in text for k in ("rent", "kiraye", "rental")):
            updated.intent = "rent"
        elif any(k in text for k in ("buy", "purchase", "kharidna", "buying")):
            updated.intent = "buy"

    if updated.category is None:
        if "premium suv" in text or "luxury suv" in text:
            updated.category = "Luxury SUV"
        elif "premium sedan" in text or "luxury sedan" in text:
            updated.category = "Luxury Sedan"
        else:
            for cat in sorted(CATEGORIES, key=len, reverse=True):
                if cat.lower() in text or (cat == "SUV" and "suv" in text):
                    updated.category = cat
                    break

    if updated.budget_max is None:
        budget = _parse_budget_amount(message, missing_field=first_missing)
        if budget is not None:
            updated.budget_max = budget

    if updated.passengers is None:
        p_count = _parse_passengers(message, missing_field=first_missing)
        if p_count is not None:
            updated.passengers = p_count

    if updated.location is None:
        for loc in LOCATIONS:
            if loc.lower() in text:
                updated.location = "Bengaluru" if loc == "Bangalore" else \
                    ("Gurugram" if loc == "Gurgaon" else loc)
                break

    if updated.target_date is None:
        m = re.search(
            r"(august|september|july|october|november|december|january|"
            r"february|march|april|may|june)\s+(\d{1,2})", text)
        if m:
            updated.target_date = f"{m.group(1).capitalize()} {m.group(2)}"
        elif "today" in text or "now" in text or "tomorrow" in text:
            updated.target_date = "Today"

    if updated.rental_duration_days is None and updated.intent == "rent":
        m = re.search(r"(\d+)\s*(?:day|days)", text)
        if m:
            updated.rental_duration_days = int(m.group(1))
        else:
            m2 = re.search(r"(\d{1,2})\s*(?:to|-|–)\s*(?:\w+\s*)?(\d{1,2})", text)
            if m2 and ("august" in text or "date" in text or "day" in text):
                try:
                    d1, d2 = int(m2.group(1)), int(m2.group(2))
                    if 0 < d2 - d1 <= 60:
                        updated.rental_duration_days = d2 - d1
                except ValueError:
                    pass

    if updated.transmission is None:
        if "automatic" in text:
            updated.transmission = "Automatic"
        elif "manual" in text:
            updated.transmission = "Manual"

    if updated.fuel_type is None:
        for fuel in FUELS:
            if fuel.lower() in text:
                updated.fuel_type = fuel
                break

    _CANON = {"Mercedes": "Mercedes-Benz", "Maruti": "Maruti Suzuki"}
    for brand in BRANDS:
        if brand.lower() in text and brand not in updated.preferred_brands:
            canon = _CANON.get(brand, brand)
            if canon not in updated.preferred_brands:
                updated.preferred_brands.append(canon)

    if "family" in text and updated.use_case is None:
        updated.use_case = "family trip"
    elif updated.use_case is None:
        for kw in ("business", "vacation", "trip", "commute", "wedding", "airport"):
            if kw in text:
                updated.use_case = kw
                break

    return updated


def _groq_extract(message: str, prefs: CarPreferences) -> Optional[CarPreferences]:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return None
    try:
        import httpx
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        system = (
            "Extract car-shopping preferences from the user's message as JSON matching "
            "this schema exactly (omit fields not mentioned, do not guess): "
            "{\n"
            "  \"intent\": \"buy\" or \"rent\",\n"
            "  \"use_case\": string,\n"
            f"  \"category\": one of {CATEGORIES},\n"
            "  \"budget_max\": number in INR rupees (CRITICAL: '20 lakh' or '20L' -> 2000000, '1.5 crore' -> 15000000, '50k' -> 50000, '7000' -> 7000),\n"
            "  \"currency\": \"INR\",\n"
            "  \"target_date\": string,\n"
            "  \"rental_duration_days\": int,\n"
            "  \"passengers\": int (seat/person count: '4 passenger' -> 4, '4' -> 4, '7 seater' -> 7),\n"
            "  \"location\": string (city name),\n"
            f"  \"fuel_type\": one of {FUELS},\n"
            "  \"transmission\": \"Automatic\" or \"Manual\",\n"
            "  \"preferred_brands\": array of brand strings\n"
            "}\n"
            "Reply with ONLY valid JSON."
        )
        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": f"User message: '{message}'\nExisting preferences: {prefs.model_dump_json(exclude_none=True)}"}
            ],
            "temperature": 0.1,
            "max_tokens": 400
        }
        resp = httpx.post(url, headers=headers, json=payload, timeout=5.0)
        if resp.status_code == 200:
            text = resp.json()["choices"][0]["message"]["content"].strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            data = json.loads(text)
            
            updated = prefs.model_copy(deep=True)
            for field, value in data.items():
                if field not in CarPreferences.model_fields or value in (None, "", []):
                    continue
                current = getattr(updated, field)
                if current in (None, "", []):
                    setattr(updated, field, value)
                elif isinstance(current, list):
                    merged = list(dict.fromkeys(current + [v for v in value if v not in current]))
                    setattr(updated, field, merged)
            return updated
    except Exception:
        pass
    return None


def _llm_extract(message: str, prefs: CarPreferences) -> Optional[CarPreferences]:
    groq_res = _groq_extract(message, prefs)
    if groq_res is not None:
        return groq_res

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        system = (
            "Extract car-shopping preferences from the user's message as JSON matching "
            "this schema exactly (omit fields not mentioned, do not guess): "
            "{intent: 'buy'|'rent', use_case: str, category: one of "
            f"{CATEGORIES}, budget_max: number, currency: str, target_date: str, "
            "rental_duration_days: int, passengers: int, location: str, "
            f"fuel_type: one of {FUELS}, transmission: 'Automatic'|'Manual', "
            "preferred_brands: [str], required_features: [str]}. "
            "Reply with ONLY the JSON object, nothing else."
        )
        resp = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=400,
            system=system,
            messages=[{"role": "user", "content": message}],
        )
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        text = text.strip().strip("`").removeprefix("json").strip()
        data = json.loads(text)
        updated = prefs.model_copy(deep=True)
        for field, value in data.items():
            if field not in CarPreferences.model_fields or value in (None, "", []):
                continue
            current = getattr(updated, field)
            if current in (None, "", []):
                setattr(updated, field, value)
            elif isinstance(current, list):
                merged = list(dict.fromkeys(current + [v for v in value if v not in current]))
                setattr(updated, field, merged)
        return updated
    except Exception:
        return None


def extract_preferences(message: str, prefs: CarPreferences) -> CarPreferences:
    # First apply deterministic extractor so known regex/amounts are captured
    updated = _deterministic_extract(message, prefs)
    # Then enrich with Groq / Anthropic LLM NLU if available
    llm_result = _llm_extract(message, updated)
    if llm_result is not None:
        return llm_result
    return updated
