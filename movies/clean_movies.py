import json
import re
import sys
from pathlib import Path

INPUT_FILE = "movies.json"
OUTPUT_FILE = "movies_clean.json"

LOCATION_NAMES = {
    "US": "United States",
    "USA": "United States",
    "UK": "United Kingdom",
}

def clean_text(value):
    if value is None:
        return None
    value = str(value).strip()
    if value == "" or value.lower() == "unknown":
        return None
    return value

def split_to_list(value):
    value = clean_text(value)
    if value is None:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]

def to_float(value):
    value = clean_text(value)
    if value is None:
        return None
    return float(value)
   
def to_int(value):
    value = clean_text(value)
    if value is None:
        return None
    return int(value)

def currency_change(value):
    value = clean_text(value)
    if value is None:
        return None
    digits = re.sub(r"[^\d]", "", value) 
    return int(digits) if digits else None

def certificate_merge(value):
    value = clean_text(value)
    if value is None:
        return None
    if value.lower() in ("not rated", "unrated"):
        return "Not rated"
    return value

def sync_location_names(value):
    value = clean_text(value)
    return LOCATION_NAMES.get(value, value)

def clean_movie(movie):
    return {
        "Title": clean_text(movie.get("Title")),
        "Rating": to_float(movie.get("Rating")),
        "Year": to_int(movie.get("Year")),
        "Month": clean_text(movie.get("Month")),
        "Certificate": certificate_merge(movie.get("Certificate")),
        "Runtime": to_int(movie.get("Runtime")),
        "Directors": split_to_list(movie.get("Directors")),
        "Stars": split_to_list(movie.get("Stars")),
        "Genre": split_to_list(movie.get("Genre")),
        "Filming_location": sync_location_names(clean_text(movie.get("Filming_location"))),
        "Budget": currency_change(movie.get("Budget")),
        "Income": currency_change(movie.get("Income")),
        "Country_of_origin": [sync_location_names(c) for c in split_to_list(movie.get("Country_of_origin"))]
    }

with open(INPUT_FILE, encoding="utf-8-sig") as f:
    movies = json.load(f)

cleaned = [clean_movie(m) for m in movies]

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(cleaned, f, indent=2, ensure_ascii=False)

print(f"Cleaned {len(cleaned)} movies -> {OUTPUT_FILE}")