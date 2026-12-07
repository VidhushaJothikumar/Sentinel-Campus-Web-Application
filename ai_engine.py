"""Local AI-style rule-based classifier for hackathon demonstration.
This module does not call an external AI service. Treat predictions as suggestions.
"""
def classify_report(text):
    value = (text or "").lower()

    rules = [
        ("Electrical / Lighting", ["electric", "wire", "spark", "light", "bulb", "power", "socket"]),
        ("Water / Plumbing", ["water", "leak", "tap", "pipe", "drain", "toilet", "flood"]),
        ("Cleanliness", ["garbage", "waste", "dustbin", "trash", "dirty", "clean"]),
        ("Infrastructure", ["road", "pothole", "building", "wall", "ceiling", "stairs", "broken"]),
        ("Safety Concern", ["unsafe", "slippery", "hazard", "emergency", "smoke", "fire", "risk"]),
        ("Facilities", ["classroom", "fan", "projector", "bench", "library", "laboratory", "lab"])
    ]
    category = "General Maintenance"
    matched = []
    for label, keywords in rules:
        hits = [word for word in keywords if word in value]
        if hits:
            category = label
            matched = hits
            break

    urgent_words = ["fire", "smoke", "spark", "exposed wire", "flood", "emergency", "unsafe"]
    if any(word in value for word in urgent_words):
        priority = "High"
    elif category in {"Water / Plumbing", "Infrastructure", "Electrical / Lighting"}:
        priority = "Medium"
    else:
        priority = "Low"

    if matched:
        explanation = f"Suggested {category} because the text includes: {', '.join(matched)}. Priority is an automated suggestion; campus staff must verify it."
    else:
        explanation = "No strong category keywords were found. General Maintenance is a fallback suggestion; campus staff should review the report."
    return category, priority, explanation
