#!/usr/bin/env python3
"""Reproducible data prep for 'Connected, Not Convinced'.
Sources (downloaded 2026-12-19):
- Trust: Our World in Data grapher 'self-reported-trust-attitudes'
  (Integrated Values Surveys / WVS-EVS, share agreeing most people can be trusted)
- Internet: Our World in Data grapher 'share-of-individuals-using-the-internet'
  (ITU via World Bank indicator IT.NET.USER.ZS)
Run: python3 prep_data.py  -> writes data.json + stats.json, prints checks.
"""
import csv, json, math, statistics, urllib.request, os

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = {
    "trust.csv": "https://ourworldindata.org/grapher/self-reported-trust-attitudes.csv?csvType=filtered&time=latest",
    "internet.csv": "https://ourworldindata.org/grapher/share-of-individuals-using-the-internet.csv?csvType=filtered&time=2024",
    "trust_full.csv": "https://ourworldindata.org/grapher/self-reported-trust-attitudes.csv",
    "internet_full.csv": "https://ourworldindata.org/grapher/share-of-individuals-using-the-internet.csv",
}

def ensure():
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    for name, url in SOURCES.items():
        path = os.path.join(HERE, "data", name)
        if not os.path.exists(path):
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 research"})
            open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())

def corr(xs, ys):
    mx, my = statistics.mean(xs), statistics.mean(ys)
    return sum((x-mx)*(y-my) for x, y in zip(xs, ys)) / math.sqrt(
        sum((x-mx)**2 for x in xs) * sum((y-my)**2 for y in ys))

def main():
    ensure()
    trust = list(csv.DictReader(open(os.path.join(HERE, "data/trust.csv"))))
    inet = {r["Code"]: r for r in csv.DictReader(open(os.path.join(HERE, "data/internet.csv"))) if r["Code"]}
    rows = []
    for r in trust:
        code = r["Code"]
        if code in inet and len(code) == 3:
            rows.append({
                "country": r["Entity"], "code": code,
                "trust": round(float(r["Trust in others"]), 1),
                "internet": round(float(inet[code]["Share of the population using the Internet"]), 1),
            })
    rows.sort(key=lambda x: -x["trust"])
    full = list(csv.DictReader(open(os.path.join(HERE, "data/internet_full.csv"))))
    series = {}
    for code, label in [("VNM", "Vietnam"), ("OWID_WRL", "World"), ("USA", "United States"), ("DNK", "Denmark")]:
        series[label] = [[int(r["Year"]), round(float(r["Share of the population using the Internet"]), 1)]
                         for r in full if r["Code"] == code and int(r["Year"]) >= 2000]
    stats = {
        "n_countries": len(rows),
        "median_trust": round(statistics.median(r["trust"] for r in rows), 1),
        "median_internet": round(statistics.median(r["internet"] for r in rows), 1),
        "majority_trust": sum(r["trust"] > 50 for r in rows),
        "internet_over_80": sum(r["internet"] > 80 for r in rows),
        "connected_low_trust": sum(r["internet"] > 80 and r["trust"] < 25 for r in rows),
        "correlation": round(corr([r["trust"] for r in rows], [r["internet"] for r in rows]), 2),
        "vietnam": next(r for r in rows if r["code"] == "VNM"),
        "united_states": next(r for r in rows if r["code"] == "USA"),
        "denmark": next(r for r in rows if r["code"] == "DNK"),
    }
    json.dump({"countries": rows, "series": series, "stats": stats},
              open(os.path.join(HERE, "data.json"), "w"), indent=1)
    json.dump(stats, open(os.path.join(HERE, "stats.json"), "w"), indent=1)
    print(json.dumps(stats, indent=1))
    assert stats["n_countries"] >= 90
    assert stats["majority_trust"] == 9
    print("CHECKS PASS")

if __name__ == "__main__":
    main()
