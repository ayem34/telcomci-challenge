"""Build the PBIR visuals for the historical HR summary page."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "reports" / "powerbi" / "TelcomCI.Report"
MODEL = ROOT / "reports" / "powerbi" / "TelcomCI.SemanticModel"
PAGE_ID = "ReportSection"
PAGE = REPORT / "definition" / "pages" / PAGE_ID
VISUALS = PAGE / "visuals"
VISUALS.mkdir(parents=True, exist_ok=True)
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
_tab_order = 1000

def uid(key: str) -> str:
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:20]

def column(table, col):
    return {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}},
        "queryRef": f"{table}.{col}",
        "nativeQueryRef": col,
    }

def measure(table, name):
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
        "queryRef": f"{table}.{name}",
        "nativeQueryRef": name,
    }

def literal(value):
    return {"expr": {"Literal": {"Value": value}}}

def write_visual(key, pos, visual, query=None, objects=None, vco=None):
    global _tab_order
    order = _tab_order
    _tab_order += 1000
    body = {
        "$schema": SCHEMA,
        "name": uid(key),
        "position": {**pos, "z": pos.get("z", order), "tabOrder": pos.get("tabOrder", order)},
        "visual": {"visualType": visual},
    }
    if query is not None:
        body["visual"]["query"] = {"queryState": query}
    if objects:
        body["visual"]["objects"] = objects
    if vco:
        body["visual"]["visualContainerObjects"] = vco
    name = uid(key)
    folder = VISUALS / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "visual.json").write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def add_title(key, text, x, y=8):
    write_visual(key, {"x": x, "y": y, "width": 1220, "height": 34}, "textbox", objects={
        "general": [{"properties": {"paragraphs": [{"textRuns": [{"value": text, "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "20px", "color": "#16324F"}}], "horizontalTextAlignment": "left"}]}}]
    }, vco={
        "background": [{"properties": {"show": literal("false")}}],
        "border": [{"properties": {"show": literal("false")}}],
        "padding": [{"properties": {"top": literal("0D"), "bottom": literal("0D"), "left": literal("0D"), "right": literal("0D")}}],
    })

def add_slicer(key, table, field, title, x, width, mode="Dropdown"):
    field_ref = column(table, field)
    write_visual(key, {"x": x, "y": 42, "width": width, "height": 80}, "slicer", query={"Values": {"projections": [field_ref]}}, objects={
        "data": [{"properties": {"mode": literal(f"'{mode}'")}}],
        "header": [{"properties": {"show": literal("true"), "text": literal(f"'{title}'")}}],
    }, vco={
        "padding": [{"properties": {"top": literal("8D"), "bottom": literal("8D"), "left": literal("8D"), "right": literal("8D")}}]
    })

def add_card(key, label, x, measure_name):
    write_visual(key, {"x": x, "y": 132, "width": 296, "height": 88}, "cardVisual", query={
        "Data": {"projections": [measure("RH_Train", measure_name)]}
    })

def visual_title(text):
    return {"title": [{"properties": {"show": literal("true"), "text": literal(f"'{text}'")}}]}

add_title("page-title", "Synthèse RH historique", 20)

for key, col, title, x, width in [
    ("filter-date", "date_reference", "Date de référence", 20, 232),
    ("filter-department", "departement", "Département", 262, 232),
    ("filter-role", "poste", "Poste", 504, 232),
    ("filter-contract", "contrat", "Contrat", 746, 232),
    ("filter-city", "ville_affectation", "Ville", 988, 272),
]:
    add_slicer(key, "RH_Train", col, title, x, width)

for args in [
    ("kpi-observations", "Observations historiques", 20, "Observations historiques"),
    ("kpi-departures", "Départs observés dans les six mois", 330, "Départs observés"),
    ("kpi-rate", "Taux de départ à 6 mois", 640, "Taux départ 6 mois"),
    ("kpi-latest", "Observations à la dernière date", 950, "Effectif observé dernière date"),
]:
    add_card(*args)

def cat(table, field):
    return column(table, field)

def measure_projection(name):
    return measure("RH_Train", name)

write_visual("trend-rate", {"x": 20, "y": 232, "width": 610, "height": 218}, "lineChart", query={
    "Category": {"projections": [cat("RH_Train", "date_reference")]},
    "Y": {"projections": [measure_projection("Taux départ 6 mois")]},
}, objects=visual_title("Taux de départ observé par date"))

write_visual("trend-volumes", {"x": 650, "y": 232, "width": 610, "height": 218}, "clusteredColumnChart", query={
    "Category": {"projections": [cat("RH_Train", "date_reference")]},
    "Y": {"projections": [measure_projection("Observations historiques"), measure_projection("Départs observés")]},
}, objects=visual_title("Observations et départs par date"))

write_visual("rate-department", {"x": 20, "y": 460, "width": 610, "height": 240}, "barChart", query={
    "Category": {"projections": [cat("RH_Train", "departement")]},
    "Y": {"projections": [measure_projection("Taux départ 6 mois")]},
    "Tooltips": {"projections": [measure_projection("Observations historiques")]},
}, objects=visual_title("Taux de départ observé par département"))

table_fields = [cat("RH_Train", "date_reference"), measure_projection("Observations historiques"), measure_projection("Départs observés"), measure_projection("Taux départ 6 mois")]
write_visual("summary-by-date", {"x": 650, "y": 460, "width": 610, "height": 240}, "tableEx", query={"Values": {"projections": table_fields}}, objects={
    **visual_title("Synthèse par date de référence"),
    "columnHeaders": [{"properties": {"columnAdjustment": literal("'growToFit'"), "autoSizeColumnWidth": literal("true")}}],
})

# Add semantic measures once; they power the KPI cards and summaries.
train_tmdl = MODEL / "definition" / "tables" / "RH_Train.tmdl"
text = train_tmdl.read_text(encoding="utf-8")
measure_block = '''
\tmeasure 'Observations historiques' = COUNTROWS ( RH_Train )
\t\tformatString: #,0
\t\tlineageTag: 96fc9066-025c-44ce-9d80-fbdd6831ee03
\tmeasure 'Départs observés' = SUM ( RH_Train[target] )
\t\tformatString: #,0
\t\tlineageTag: 9a3114dc-c944-41bc-9d50-4a22809bdf9c
\tmeasure 'Taux départ 6 mois' = DIVIDE ( [Départs observés], [Observations historiques] )
\t\tformatString: 0.0%;-0.0%;0.0%
\t\tlineageTag: 201bbca8-9c35-4688-93fa-a8e4fc92b764
\tmeasure 'Effectif observé dernière date' =
\t\t\tVAR DerniereDateVisible = MAXX ( ALLSELECTED ( RH_Train[date_reference] ), RH_Train[date_reference] )
\t\t\tRETURN CALCULATE ( COUNTROWS ( RH_Train ), REMOVEFILTERS ( RH_Train[date_reference] ), RH_Train[date_reference] = DerniereDateVisible )
\t\tformatString: #,0
\t\tlineageTag: a9d2e572-dfbe-4cfc-91a4-a4c047d3cafa
'''
if "measure 'Observations historiques'" not in text:
    train_tmdl.write_text(text.rstrip() + "\n" + measure_block, encoding="utf-8")
    text = train_tmdl.read_text(encoding="utf-8")
if "measure 'Effectif observé dernière date'" not in text:
    latest_measure = "\tmeasure 'Effectif observé dernière date' = CALCULATE ( COUNTROWS ( RH_Train ), RH_Train[date_reference] = MAXX ( ALLSELECTED ( RH_Train[date_reference] ), RH_Train[date_reference] ) )\n\t\tformatString: #,0\n\t\tlineageTag: a9d2e572-dfbe-4cfc-91a4-a4c047d3cafa\n\n"
    anchor = "\tcolumn id\n"
    if anchor not in text:
        raise RuntimeError("Could not find the first RH_Train column to insert the KPI measure")
    train_tmdl.write_text(text.replace(anchor, latest_measure + anchor, 1), encoding="utf-8")

print(f"Created {len(list(VISUALS.glob('*/visual.json')))} PBIR visuals in {PAGE}")
