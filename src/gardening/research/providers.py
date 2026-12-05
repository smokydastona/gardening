"""Public, unauthenticated botanical research endpoints and diagnostics probes."""

from __future__ import annotations

import urllib.parse

PROVIDERS = {
    "GBIF": {
        "kind": "taxonomy_api",
        "url": lambda name: "https://api.gbif.org/v1/species/match?"
        + urllib.parse.urlencode({"name": name, "kingdom": "Plantae", "verbose": "true"}),
    },
    "ITIS": {
        "kind": "taxonomy_api",
        "url": lambda name: "https://www.itis.gov/ITISWebService/jsonservice/searchByScientificName?"
        + urllib.parse.urlencode({"srchKey": name}),
    },
    "iNaturalist": {
        "kind": "photo_discovery_api",
        "url": lambda name: "https://api.inaturalist.org/v1/taxa/autocomplete?"
        + urllib.parse.urlencode({"q": name, "per_page": 10}),
    },
    "Crossref": {
        "kind": "literature_discovery_api",
        "url": lambda name: "https://api.crossref.org/works?"
        + urllib.parse.urlencode({"query.bibliographic": name, "rows": 5}),
    },
    "OpenAlex": {
        "kind": "literature_discovery_api",
        "url": lambda name: "https://api.openalex.org/works?"
        + urllib.parse.urlencode({"search": name, "per-page": 5}),
    },
}

DIAGNOSTIC_ENDPOINTS = {
    "GBIF": "https://api.gbif.org/v1/species/match?name=Camassia%20quamash",
    "POWO": "https://powo.science.kew.org/",
    "WFO": "https://www.worldfloraonline.org/",
    "ITIS": "https://www.itis.gov/ITISWebService/jsonservice/searchByScientificName?srchKey=Camassia%20quamash",
    "E-Flora BC": "https://linnet.geog.ubc.ca/DB_Query/QueryForm.aspx",
    "Burke Herbarium": "https://burkeherbarium.org/imagecollection/",
    "BC CDC": "https://a100.gov.bc.ca/pub/eswp/",
    "USDA PLANTS": "https://plants.usda.gov/",
    "Flora of North America": "https://beta.floranorthamerica.org/",
    "Biodiversity Heritage Library": "https://www.biodiversitylibrary.org/api3",
    "Internet Archive": "https://archive.org/advancedsearch.php?q=Camassia&rows=1&output=json",
    "Crossref": "https://api.crossref.org/works?query.bibliographic=Camassia&rows=1",
    "OpenAlex": "https://api.openalex.org/works?search=Camassia&per-page=1",
    "Europe PMC": "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=Camassia&pageSize=1&format=json",
    "Wikimedia Commons": "https://commons.wikimedia.org/w/api.php?action=query&list=search&srsearch=Camassia&format=json",
    "iNaturalist": "https://api.inaturalist.org/v1/taxa/autocomplete?q=Camassia&per_page=1",
}


def build_search_url(provider: str, name: str) -> str:
    try:
        return PROVIDERS[provider]["url"](name)
    except KeyError as error:
        raise ValueError(f"Unknown research provider {provider!r}") from error
