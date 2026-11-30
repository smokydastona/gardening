"""Searchable, repository-backed catalogue of reference images with per-image rights status.

Three categories are kept strictly apart and never merged:
  botanical-evidence  photographs/specimens that may support plant morphology (still need review)
  historical-style    plates for technique, composition, colour and paper; NEVER anatomy evidence
  decorative          borders, ornaments, typography
The catalogue only reads manifests. It never verifies rights or identity.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from PIL import Image

from gardening.illustrations import acquisition, historical_acquisition, reference_library

CATEGORIES = ("botanical-evidence", "historical-style", "decorative")
OUT_JSON = "plant_illustrations/manifests/reference_catalogue.json"
OUT_CSV = "plant_illustrations/manifests/reference_catalogue.csv"
OUT_HTML = "plant_illustrations/reports/reference_catalogue.html"
THUMBS = "plant_illustrations/reports/catalogue_thumbs"
FIELDS = (
    "id",
    "category",
    "purpose",
    "title",
    "creator",
    "date",
    "institution",
    "licence",
    "copyright_status",
    "ai_input_permitted",
    "ai_input_status",
    "verification",
    "source_url",
    "width",
    "height",
    "sha256",
    "file",
    "plant",
)


def _json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def collect(repo: Path) -> list[dict]:
    entries = []
    library = _json(repo / reference_library.MANIFEST, {"records": []})["records"]
    for r in library:
        entries.append(
            {
                "id": r["id"],
                "category": r.get("category", "historical-style"),
                "purpose": r.get("purpose", ""),
                "title": r.get("publication", ""),
                "creator": r.get("creator", ""),
                "date": r.get("approximate_date", ""),
                "institution": r.get("institution", ""),
                "licence": r.get("licence", ""),
                "copyright_status": r.get("copyright_status", ""),
                "ai_input_permitted": bool(r.get("ai_input_permitted")),
                "verification": f"rights verified by {r.get('rights_verified_by', '?')}",
                "source_url": r.get("source_url", ""),
                "width": r.get("width", 0),
                "height": r.get("height", 0),
                "sha256": r.get("sha256", ""),
                "file": f"{reference_library.DIRECTORY}/{r.get('file', '')}",
                "plant": "",
            }
        )
    for r in _json(repo / historical_acquisition.CANDIDATES, []):
        entries.append(
            {
                "id": r["id"],
                "category": "historical-style",
                "purpose": r.get("purpose", ""),
                "title": r.get("publication", ""),
                "creator": r.get("creator", ""),
                "date": r.get("approximate_date", ""),
                "institution": "British Library (digitised)",
                "licence": r.get("licence", ""),
                "copyright_status": r.get("copyright_status", ""),
                "ai_input_permitted": False,
                "verification": "UNVERIFIED: rights and subject need human review",
                "source_url": r.get("source_url", ""),
                "width": r.get("width", 0),
                "height": r.get("height", 0),
                "sha256": r.get("sha256", ""),
                "file": f"{historical_acquisition.UNVERIFIED}/{r.get('file', '')}",
                "plant": "",
            }
        )
    queue = _json(repo / acquisition.QUEUE, [])
    for r in queue:
        entries.append(
            {
                "id": f"ev-{r['sha256'][:12]}",
                "category": "botanical-evidence",
                "purpose": r.get("view_guess", "unclassified"),
                "title": r.get("original_filename", ""),
                "creator": r.get("creator", ""),
                "date": r.get("downloaded_at_utc", "")[:10],
                "institution": "Wikimedia Commons",
                "licence": r.get("license", ""),
                "copyright_status": r.get("licence_class", ""),
                "ai_input_permitted": bool(r.get("ai_input_permitted")),
                "verification": "UNVERIFIED: identification and licence need human review",
                "source_url": r.get("source_url", ""),
                "width": r.get("width", 0),
                "height": r.get("height", 0),
                "sha256": r.get("sha256", ""),
                "file": r.get("path", ""),
                "plant": r.get("plant_key", ""),
            }
        )
    for entry in entries:
        entry["ai_input_status"] = "AI_INPUT_PENDING_REVIEW"
    for entry, source in zip(entries[: len(library)], library):
        entry["ai_input_status"] = (
            "AI_INPUT_PERMITTED" if source.get("ai_input_permitted") else "AI_INPUT_PENDING_REVIEW"
        )
    for entry, source in zip(entries[-len(queue) :] if queue else [], queue):
        basis = source.get("ai_input_basis") or (
            "permitted" if source.get("ai_input_permitted") else "unverified"
        )
        entry["ai_input_status"] = acquisition.ai_input_status(basis)
    return sorted(entries, key=lambda e: (e["category"], e["id"]))


def search(
    entries: list[dict],
    text: str = "",
    category: str = "",
    purpose: str = "",
    licence: str = "",
    verified: bool | None = None,
    min_width: int = 0,
    min_height: int = 0,
    period: str = "",
) -> list[dict]:
    words = text.lower().split()
    out = []
    for e in entries:
        hay = " ".join(
            str(e[f])
            for f in ("title", "creator", "institution", "plant", "purpose", "date", "licence")
        ).lower()
        if any(w not in hay for w in words):
            continue
        if category and e["category"] != category or purpose and e["purpose"] != purpose:
            continue
        if licence and licence.lower() not in e["licence"].lower():
            continue
        if verified is not None and e["verification"].startswith("rights verified") != verified:
            continue
        if int(e["width"] or 0) < min_width or int(e["height"] or 0) < min_height:
            continue
        if period and not str(e["date"]).startswith(period):
            continue
        out.append(e)
    return out


def _thumbnail(repo: Path, entry: dict) -> str:
    source = repo / entry["file"]
    if not source.is_file():
        return ""
    target = repo / THUMBS / f"{entry['id']}.jpg"
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(source) as image:
            image = image.convert("RGB")
            image.thumbnail((320, 320))
            image.save(target, "JPEG", quality=80)
    return f"catalogue_thumbs/{entry['id']}.jpg"


HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Errington reference catalogue</title>
<style>body{font:15px Georgia,serif;margin:1.5rem;background:#f6f0e0;color:#2b2318}input,select{margin:.2rem;padding:.3rem}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:1rem}.c{background:#fffaf0;border:1px solid #cdbf9f;padding:.6rem}
.c img{max-width:100%;max-height:300px;display:block;margin:auto}.b{font-size:12px;padding:1px 6px;border-radius:3px;background:#e8d9b0}.u{background:#f0c4b8}
small{display:block;word-break:break-word}</style>
<h1>Reference catalogue</h1>
<p>Historical-style and decorative images teach presentation only. They are <b>never</b> evidence of a plant's anatomy. Items marked UNVERIFIED have not had their rights or subject checked by a person.</p>
<input id="q" placeholder="Search title, creator, plant, date…"><select id="cat"><option value="">All categories</option></select>
<select id="pur"><option value="">All purposes</option></select><select id="ver"><option value="">Any verification</option><option value="y">Rights verified</option><option value="n">Unverified</option></select>
<span id="n"></span><p><a href="../manifests/reference_catalogue.csv">Download provenance CSV</a> · <a href="../manifests/reference_catalogue.json">JSON</a></p>
<div class="g" id="g"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const $=id=>document.getElementById(id);
for(const [id,k] of [['cat','category'],['pur','purpose']])[...new Set(D.map(e=>e[k]).filter(Boolean))].sort().forEach(v=>{const o=document.createElement('option');o.value=o.textContent=v;$(id).append(o)});
function row(label,val){const s=document.createElement('small');s.textContent=label+': '+val;return s}
function draw(){const q=$('q').value.toLowerCase().split(/\\s+/).filter(Boolean),g=$('g');g.replaceChildren();let n=0;
for(const e of D){const h=[e.title,e.creator,e.institution,e.plant,e.purpose,e.date,e.licence].join(' ').toLowerCase();
if(q.some(w=>!h.includes(w))||($('cat').value&&e.category!==$('cat').value)||($('pur').value&&e.purpose!==$('pur').value))continue;
const v=e.verification.startsWith('rights verified');if(($('ver').value==='y'&&!v)||($('ver').value==='n'&&v))continue;n++;
const c=document.createElement('div');c.className='c';
if(e.thumb){const i=document.createElement('img');i.loading='lazy';i.src=e.thumb;i.alt=e.title;c.append(i)}
const b=document.createElement('span');b.className='b'+(v?'':' u');b.textContent=e.verification;c.append(b);
c.append(row('Category',e.category),row('Purpose',e.purpose),row('Title',e.title),row('Creator',e.creator),row('Date',e.date),row('Licence',e.licence),row('Size',e.width+'×'+e.height));
const a=document.createElement('a');a.textContent='Original source';a.href=/^https:/.test(e.source_url)?e.source_url:'#';a.rel='noopener noreferrer';c.append(a);g.append(c)}
$('n').textContent=' '+n+' of '+D.length+' shown'}
for(const id of['q','cat','pur','ver'])$(id).addEventListener('input',draw);draw();
</script></html>
"""


def write_catalogue(repo: Path) -> list[dict]:
    entries = collect(repo)
    for e in entries:
        e["thumb"] = _thumbnail(repo, e)
    (repo / OUT_JSON).write_text(
        json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (repo / OUT_CSV).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(entries)
    page = HTML.replace("__DATA__", json.dumps(entries, ensure_ascii=False).replace("</", "<\\/"))
    (repo / OUT_HTML).parent.mkdir(parents=True, exist_ok=True)
    (repo / OUT_HTML).write_text(page, encoding="utf-8")
    return entries


def export_zip(repo: Path, ids: list[str], out: Path, include_unverified: bool = False) -> dict:
    """ZIP of selected images with JSON/CSV provenance. Unverified items need an explicit opt-in."""
    by_id = {e["id"]: e for e in collect(repo)}
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        raise ValueError(f"unknown reference ids: {', '.join(unknown)}")
    chosen = [by_id[i] for i in ids]
    skipped = [
        e["id"]
        for e in chosen
        if not e["verification"].startswith("rights verified") and not include_unverified
    ]
    chosen = [e for e in chosen if e["id"] not in skipped]
    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(chosen)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for e in chosen:
            source = repo / e["file"]
            if not source.is_file():
                raise ValueError(f"{e['id']}: file missing")
            if hashlib.sha256(source.read_bytes()).hexdigest() != e["sha256"]:
                raise ValueError(f"{e['id']}: file does not match recorded sha256")
            archive.write(source, f"images/{re.sub(r'[^A-Za-z0-9._-]+', '_', source.name)}")
        archive.writestr("provenance.json", json.dumps(chosen, indent=2, ensure_ascii=False))
        archive.writestr("provenance.csv", csv_buffer.getvalue())
        archive.writestr(
            "README.txt",
            "Historical-style and decorative images are never botanical anatomy evidence. UNVERIFIED items have not had rights checked by a person.\n",
        )
    return {"exported": [e["id"] for e in chosen], "skipped_unverified": skipped}
