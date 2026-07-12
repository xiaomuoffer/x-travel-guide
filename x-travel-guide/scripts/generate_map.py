#!/usr/bin/env python3
"""
Travel Guide Map Data Generator

Geocodes place names to coordinates using the free Nominatim API (OpenStreetMap).
Outputs JSON ready for embedding into the HTML guide template's __MAP_MARKERS__ placeholder.

Usage:
  python generate_map.py --places '["故宫","天安门","王府井"]' --city "北京"
  python generate_map.py --file places.txt --city "Tokyo"

The output JSON format:
[
  {"name": "故宫", "lat": 39.9163, "lng": 116.3972, "day": 1, "type": "attraction", "notes": "..."},
  ...
]
"""

import argparse
import json
import sys
import time
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path


def geocode(query: str, timeout: int = 10) -> tuple[float, float] | None:
    """
    Geocode a place name using Nominatim (OpenStreetMap).
    Returns (lat, lng) or None if not found.
    Implements Nominatim's 1-second rate limit requirement.
    """
    url = "https://nominatim.openstreetmap.org/search"
    params = urllib.parse.urlencode({
        "q": query,
        "format": "json",
        "limit": 1,
        "addressdetails": 0,
    })
    full_url = f"{url}?{params}"

    req = urllib.request.Request(full_url)
    req.add_header("User-Agent", "TravelGuideSkill/1.0 (travel-guide-generator)")
    req.add_header("Accept-Language", "zh-CN,zh;q=0.9,en;q=0.8")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data:
                return float(data[0]["lat"]), float(data[0]["lon"])
            return None
    except Exception as e:
        print(f"  ⚠️ Geocoding failed for '{query}': {e}", file=sys.stderr)
        return None


def geocode_batch(places: list[dict], delay: float = 1.1) -> list[dict]:
    """
    Geocode a batch of places with proper rate limiting.
    Each dict should have: name, day, type, notes (optional).
    Adds lat/lng to each dict.
    """
    results = []
    total = len(places)
    for i, place in enumerate(places):
        name = place.get("name", "")
        query = place.get("geocode_query", name)  # allow override query
        print(f"  [{i+1}/{total}] Geocoding: {name}", file=sys.stderr)
        coords = geocode(query)
        if coords:
            place["lat"] = coords[0]
            place["lng"] = coords[1]
            print(f"    ✅ {coords[0]:.4f}, {coords[1]:.4f}", file=sys.stderr)
        else:
            print(f"    ❌ Not found — set coordinates manually", file=sys.stderr)
        results.append(place)
        if i < total - 1:
            time.sleep(delay)  # Respect Nominatim rate limit
    return results


def main():
    parser = argparse.ArgumentParser(
        description="Generate map marker data for travel guide"
    )
    parser.add_argument(
        "--places",
        type=str,
        help='JSON string of places: [{"name":"故宫","day":1,"type":"attraction","notes":"..."}]',
    )
    parser.add_argument(
        "--file",
        type=str,
        help="JSON file with places array",
    )
    parser.add_argument(
        "--city",
        type=str,
        default="",
        help="City name to append to geocoding queries for better results",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="-",
        help="Output JSON file path (default: stdout)",
    )
    parser.add_argument(
        "--map-center",
        type=str,
        help="City center to geocode for map center: 'lat,lng' or place name",
    )
    parser.add_argument(
        "--map-zoom",
        type=int,
        default=13,
        help="Default zoom level (default: 13)",
    )

    args = parser.parse_args()

    # Load places
    places = None
    if args.places:
        places = json.loads(args.places)
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            places = json.load(f)
    else:
        print("Error: --places or --file required", file=sys.stderr)
        sys.exit(1)

    if not places:
        print("Error: empty places list", file=sys.stderr)
        sys.exit(1)

    # Augment queries with city name
    if args.city:
        for p in places:
            if "geocode_query" not in p:
                p["geocode_query"] = f"{p['name']}, {args.city}"

    # Geocode all places
    print(f"Geocoding {len(places)} places...", file=sys.stderr)
    results = geocode_batch(places)

    # Build output
    output = {
        "markers": results,
        "map_center": None,
        "map_zoom": args.map_zoom,
    }

    # Resolve map center
    if args.map_center:
        try:
            lat, lng = args.map_center.split(",")
            output["map_center"] = [float(lat), float(lng)]
        except ValueError:
            # Treat as place name to geocode
            coords = geocode(args.map_center)
            if coords:
                output["map_center"] = [coords[0], coords[1]]
    else:
        # Auto-center: average of all successfully geocoded markers
        valid = [r for r in results if "lat" in r]
        if valid:
            avg_lat = sum(r["lat"] for r in valid) / len(valid)
            avg_lng = sum(r["lng"] for r in valid) / len(valid)
            output["map_center"] = [avg_lat, avg_lng]

    # Output
    json_str = json.dumps(output, ensure_ascii=False, indent=2)
    if args.output == "-":
        print(json_str)
    else:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(json_str)
        print(f"\n✅ Map data saved to: {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
