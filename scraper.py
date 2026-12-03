import json
import os
import requests
from marktplaats import SearchQuery, SortBy, SortOrder

SEEN_FILE = "seen_ids.json"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC")

def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_seen(seen_ids):
    with open(SEEN_FILE, "w") as f:
        # Bewaar de laatste 500 ID's om het bestand klein te houden
        json.dump(list(seen_ids)[-500:], f)

def send_notification(title, price, location, url):
    if not NTFY_TOPIC:
        print("Geen NTFY_TOPIC ingesteld.")
        return
    
    message = f"Prijs: {price}\nLocatie: {location}"
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": f"Thule gevonden: {title}".encode("utf-8"),
            "Click": url,
            "Tags": "car,package"
        }
    )

def main():
    seen_ids = load_seen()
    
    search = SearchQuery(
        query="Thule dakkoffer",
        zip_code="3079PS",      # Pas eventueel aan naar jouw postcode
        distance_km=90,         # Maximale afstand in km
        limit=15,
        sort_by=SortBy.DATE,
        sort_order=SortOrder.DESC
    )

    listings = search.get_listings()
    new_found = False

    # Keer om zodat oudste nieuwe advertentie eerst komt
    for item in reversed(listings):
        item_id = item.link
        if item_id not in seen_ids:
            seen_ids.add(item_id)
            new_found = True
            
            # Sla de eerste run over om niet direct 15 oude meldingen te krijgen
            if len(seen_ids) > 15:
                price_str = item.price_as_string(lang="nl")
                city = getattr(item.location, "cityName", "Onbekend")
                print(f"Nieuw: {item.title} - {price_str}")
                send_notification(item.title, price_str, city, item.link)

    if new_found:
        save_seen(seen_ids)

if __name__ == "__main__":
    main()
