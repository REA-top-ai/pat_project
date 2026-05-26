import requests


# ── OpenSanctions ────────────────────────────────────────────────────────
# Санкционные списки, PEP (политически значимые лица), террористы
# Бесплатный план: 10,000 запросов/мес
# Регистрация: https://www.opensanctions.org/api/

def search_opensanctions(name: str) -> list[dict]:
    url = "https://api.opensanctions.org/search/default"
    API = os.environ.get("OPENSANCTIONS_API_KEY", "bf6d3e9ae8111280e43ad34f83950aa5")

    headers = {
        "Authorization": f"Bearer {API}",
        "User-Agent": "PersonLookup/1.0",
    }
    params = {"q": name, "limit": 5}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        parsed = []
        for item in data.get("results", []):
            parsed.append({
                "name":       item.get("caption", name),
                "phones":     item.get("phones", []),
                "countries":  item.get("properties", {}).get("country", []),
                "datasets":   item.get("datasets", []),
                "topics":     item.get("topics", []),
            })
        return parsed

    except requests.exceptions.Timeout:
        print("OpenSanctions: timeout")
        return []
    except requests.exceptions.RequestException as e:
        print(f"OpenSanctions error: {e}")
        return []


# ── Wikidata SPARQL ──────────────────────────────────────────────────────
# Биография, должности, партии, награды — публичные персоны
# Полностью бесплатно, без ключа

def search_wikidata(name: str) -> dict | None:
    url = "https://query.wikidata.org/sparql"

    sparql_query = f"""
    SELECT ?item ?description ?birthDate ?deathDate ?occupation ?citizenship ?party ?award
    WHERE {{
      ?item wdt:P31 wd:Q5 .
      ?item rdfs:label "{name}"@en .
      ?item schema:description ?description .
      FILTER(LANG(?description) = "en")
      OPTIONAL {{ ?item wdt:P569 ?birthDate . }}
      OPTIONAL {{ ?item wdt:P570 ?deathDate . }}
      OPTIONAL {{
        ?item wdt:P106 ?occItem .
        ?occItem rdfs:label ?occupation .
        FILTER(LANG(?occupation) = "en")
      }}
      OPTIONAL {{
        ?item wdt:P27 ?citItem .
        ?citItem rdfs:label ?citizenship .
        FILTER(LANG(?citizenship) = "en")
      }}
      OPTIONAL {{
        ?item wdt:P102 ?partyItem .
        ?partyItem rdfs:label ?party .
        FILTER(LANG(?party) = "en")
      }}
      OPTIONAL {{
        ?item wdt:P166 ?awardItem .
        ?awardItem rdfs:label ?award .
        FILTER(LANG(?award) = "en")
      }}
    }}
    LIMIT 20
    """

    try:
        response = requests.get(
            url,
            params={"query": sparql_query, "format": "json"},
            headers={"User-Agent": "PersonLookup/1.0"},
            timeout=10,
        )
        response.raise_for_status()
        bindings = response.json().get("results", {}).get("bindings", [])
        if not bindings:
            return None

        occupations  = set()
        citizenships = set()
        parties      = set()
        awards       = set()
        description  = ""
        birth_date   = ""
        death_date   = ""

        for item in bindings:
            if "occupation"   in item: occupations.add(item["occupation"]["value"])
            if "citizenship"  in item: citizenships.add(item["citizenship"]["value"])
            if "party"        in item: parties.add(item["party"]["value"])
            if "award"        in item: awards.add(item["award"]["value"])
            if "description"  in item and not description:
                description = item["description"]["value"]
            if "birthDate"    in item and not birth_date:
                birth_date = item["birthDate"]["value"][:10]
            if "deathDate"    in item and not death_date:
                death_date = item["deathDate"]["value"][:10]

        return {
            "description":  description,
            "birth_date":   birth_date,
            "death_date":   death_date,
            "occupations":  list(occupations),
            "citizenships": list(citizenships),
            "parties":      list(parties),
            "awards":       list(awards),
        }

    except requests.exceptions.RequestException as e:
        print(f"Wikidata error: {e}")
        return None


# ── Wikipedia REST API ───────────────────────────────────────────────────
# Краткое описание + ссылка на статью
# Полностью бесплатно, без ключа
# Документация: https://en.wikipedia.org/api/rest_v1/

def search_wikipedia(name: str) -> dict | None:
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(name)}"

    try:
        response = requests.get(
            url,
            headers={"User-Agent": "PersonLookup/1.0"},
            timeout=10,
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        data = response.json()

        if data.get("type") == "disambiguation":
            return None

        return {
            "extract":   data.get("extract", ""),
            "url":       data.get("content_urls", {}).get("desktop", {}).get("page", ""),
            "thumbnail": data.get("thumbnail", {}).get("source", ""),
        }

    except requests.exceptions.RequestException as e:
        print(f"Wikipedia error: {e}")
        return None


# ── merge ────────────────────────────────────────────────────────────────

import os

def merge_results(name: str) -> dict:
    print(f"Поиск по: {name!r}")

    sanctions = search_opensanctions(name)
    wiki      = search_wikidata(name)
    wikipedia = search_wikipedia(name)

    return {
        "query":      name,
        "sanctions":  sanctions,
        "wikidata":   wiki,
        "wikipedia":  wikipedia,
    }