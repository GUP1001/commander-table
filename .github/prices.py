"""Today's cheapest near-mint copy of every Magic card on ManaPool, boiled down for a phone: python3 prices.py <out.json>
{"at": when ManaPool made the list, "n": cards, "p": {"Sol Ring": [cents, "c21/263/sol-ring"]}}   manapool.com/card/<path> is the page of that copy.
Only copies in stock, and only printings that may be played in tournaments."""
import json, re, sys, time, urllib.request
SKIP = {"CED", "CEI", "30A", "PTC"}


def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "CommanderTable-prices/1.0", "Accept": "application/json"}), timeout=180) as r:
                return json.load(r)
        except Exception as e:
            print("try", k + 1, repr(e)[:150]); time.sleep(15 * (k + 1))
    sys.exit("ManaPool did not answer; the last price file stays")


def main(out):
    d = get("https://manapool.com/api/v1/prices/singles"); best = {}
    for r in d["data"]:
        if not r.get("available_quantity") or r["set_code"].startswith("WC") or r["set_code"] in SKIP or r.get("is_oversized"):
            continue
        nm = r.get("price_cents_nm"); c = nm or r.get("price_cents"); k = (not nm, c)      # near mint anywhere comes before a played copy
        if c and (r["name"] not in best or k < best[r["name"]][0]):
            best[r["name"]] = [k, [c, re.sub(r"^https?://manapool\.com/card/", "", r.get("url") or "")]]
    if len(best) < 20000:
        sys.exit(f"only {len(best)} cards: that can't be the whole list; the last price file stays")
    json.dump({"at": d["meta"]["as_of"], "n": len(best), "p": {n: x[1] for n, x in sorted(best.items())}}, open(out, "w"), separators=(",", ":"), ensure_ascii=False)
    print(len(best), "cards, prices of", d["meta"]["as_of"])


main(sys.argv[1])
