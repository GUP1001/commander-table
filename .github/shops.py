"""Card Kingdom and TCGplayer, for a phone: python3 shops.py <out.json> [the file of last time]
{"ck_at", "tcg_at", "p": {"Sol Ring": [ck cents, "mtg/commander-2021/sol-ring", tcg cents, tcgplayer product]}}   a 0 or "" where a shop has none.
Card Kingdom: its public price list, the cheapest near-mint copy in stock. TCGplayer: the market price of the cheapest printing, which Scryfall takes over from TCGplayer once a day.
Both lists change once or twice a day, so a file younger than five hours is kept as it is."""
import gzip, json, os, re, shutil, sys, time, urllib.request
from datetime import datetime, timezone
SKIP = {"ced", "cei", "30a", "ptc"}
UA = {"User-Agent": "CommanderTable-prices/1.0", "Accept": "application/json;q=0.9,*/*;q=0.8"}


def open_(url):
    for k in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180)
        except Exception as e:
            print("try", k + 1, url[:60], repr(e)[:150]); time.sleep(15 * (k + 1))
    return None


def main(out, old):
    last = json.load(open(old)) if old and os.path.exists(old) and os.path.getsize(old) else {"p": {}}
    now = datetime.now(timezone.utc)
    if last.get("made") and (now - datetime.fromisoformat(last["made"])).total_seconds() < 5 * 3600:
        shutil.copy(old, out); return print("still fresh")
    bulk = open_("https://api.scryfall.com/bulk-data"); ids, tcg, ck = {}, {}, {}
    if bulk:
        b = next(x for x in json.load(bulk)["data"] if x["type"] == "default_cards")
        with open_(b["jsonl_download_uri"]) as r, gzip.open(r, "rt", encoding="utf-8") as f:
            for l in f:
                c = json.loads(l)
                if c.get("digital") or c.get("oversized") or c["set"] in SKIP or re.match("wc[0-9]", c["set"]) or c.get("set_type") == "memorabilia" or c.get("layout") in ("token", "double_faced_token", "art_series", "emblem"):
                    continue
                n = c["name"] if c.get("layout") != "reversible_card" else c["name"].split(" // ")[0]; ids[c["id"]] = n; p = c.get("prices") or {}
                for k, i in (("usd", "tcgplayer_id"), ("usd_etched", "tcgplayer_etched_id"), ("usd_foil", "tcgplayer_id")):
                    if p.get(k) and (k != "usd_foil" or not p.get("usd")):
                        v = round(float(p[k]) * 100)
                        if v and (n not in tcg or v < tcg[n][0]):
                            tcg[n] = [v, c.get(i) or 0]
    d = open_("https://api.cardkingdom.com/api/v2/pricelist") if ids else None; d = json.load(d) if d else {"data": [], "meta": {}}
    for r in d["data"]:
        n, q = ids.get(r.get("scryfall_id")), r.get("condition_values") or {}
        if "tournament" in (r.get("variation") or "").lower() or "not-tournament-legal" in r["url"]:
            continue                                     # display cards that no table allows
        if n and q.get("nm_qty"):
            v = round(float(q["nm_price"]) * 100)
            if v and (n not in ck or v < ck[n][0]):
                ck[n] = [v, r["url"]]
    res = {"made": now.isoformat(timespec="seconds"), "ck_at": d["meta"].get("created_at"), "tcg_at": b["updated_at"] if bulk else None}
    if len(ck) < 15000 or len(tcg) < 20000:            # one of the two did not answer properly: its prices of last time stay
        print("incomplete:", len(ck), "Card Kingdom,", len(tcg), "TCGplayer")
        if not last["p"]:
            sys.exit(1)
        if len(ck) < 15000:
            ck = {n: x[:2] for n, x in last["p"].items() if x[0]}; res["ck_at"] = last.get("ck_at")
        if len(tcg) < 20000:
            tcg = {n: x[2:] for n, x in last["p"].items() if x[2]}; res["tcg_at"] = last.get("tcg_at")
    res["p"] = {n: [*ck.get(n, (0, "")), *tcg.get(n, (0, 0))] for n in sorted({*ck, *tcg})}
    json.dump(res, open(out, "w"), separators=(",", ":"), ensure_ascii=False)
    print(len(ck), "cards at Card Kingdom of", res["ck_at"], "|", len(tcg), "at TCGplayer of", res["tcg_at"])


main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
