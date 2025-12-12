import os
import json
import time
import random
from pathlib import Path
from serpapi.google_search import GoogleSearch


# ----------------------------------------------------
# Local Validator (same structure as your project)
# ----------------------------------------------------
class LocalValidator:
    def validate(self, pname, title, source):
        # Simple validation logic for now
        return json.dumps({
            "match": pname.lower() in title.lower(),
            "confidence": 0.80,
            "reason": f"Basic match check between '{pname}' and '{title}'."
        })


# ----------------------------------------------------
# Compare price using real SerpAPI
# ----------------------------------------------------
def compare_single_product_real(product_name, out_dir="./real_output"):
    serp_key = "9831d9bf3bab5e19769f3bf5f8dc8da43fcac76aad3882b538efbb768c220f72"

    if not serp_key:
        print("❌ SERPAPI_KEY not found in environment.")
        print("Set it using:")
        print("   export SERPAPI_KEY='your_key_here'  (mac/linux)")
        print("   set SERPAPI_KEY=your_key_here       (windows)")
        return

    out_path = Path(out_dir)
    raw_dir = out_path / "raw"
    out_path.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n🔍 Searching real competitor data for: {product_name}")

    # ------------------------------
    # Build SerpAPI request
    # ------------------------------
    params = {
        "engine": "google_shopping",
        "q": product_name,
        "api_key": serp_key,
        "gl": "in",
        "hl": "en"
    }

    try:
        search = GoogleSearch(params)
        serp_results = search.get_dict()
        items = serp_results.get("shopping_results", [])
    except Exception as e:
        print("❌ Error from SerpAPI:", e)
        return

    # Save raw response
    raw_file = raw_dir / f"{product_name.replace(' ', '_')}_raw.json"
    with open(raw_file, "w", encoding="utf-8") as f:
        json.dump(serp_results, f, indent=2, ensure_ascii=False)

    print(f"📁 Raw API response saved → {raw_file}")

    if not items:
        print("⚠️ No shopping results found!")
        return

    # Validation
    validator = LocalValidator()
    validated_competitors = []

    for item in items[:5]:  # Pick top 5 competitors
        title = item.get("title")
        price = item.get("price")
        link = item.get("product_link")
        source = item.get("source", "Unknown")

        validation = json.loads(validator.validate(product_name, title, source))

        validated_competitors.append({
            "title": title,
            "price": price,
            "link": link,
            "source": source,
            "validation": validation
        })

        time.sleep(random.uniform(0.3, 0.7))  # polite delay

    # Save readable summary
    summary_file = out_path / "summary.txt"
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write(f"Product: {product_name}\n\n")
        for c in validated_competitors:
            f.write(f"- {c['source']}: {c['title']} ({c['price']})\n")
            f.write(f"  Link: {c['link']}\n")
            f.write(f"  Validation: {json.dumps(c['validation'], ensure_ascii=False)}\n\n")

    print(f"✅ Summary saved → {summary_file}")

    return validated_competitors


# ----------------------------------------------------
# MAIN EXECUTION
# ----------------------------------------------------
if __name__ == "__main__":
    pname = input("Enter product name: ")
    compare_single_product_real(pname)
