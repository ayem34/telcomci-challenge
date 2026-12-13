from pathlib import Path
import csv, json, shutil

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "reports" / "powerbi"
MODEL = OUT / "TelcomCI.SemanticModel"
TABLES = MODEL / "definition" / "tables"
if (OUT / "TelcomCI.pbip").exists() and (OUT / "TelcomCI.Report" / "definition" / "pages" / "ReportSection" / "page.json").exists():
    # Power BI Desktop normalizes report metadata when it opens the PBIP. Never
    # overwrite that valid scaffold with the bootstrap's minimal starter JSON.
    import runpy
    print("Projet PBIP déjà initialisé; génération des visuels de la page 1.")
    runpy.run_path(str(ROOT / "create_page1_visuals.py"))
    raise SystemExit(0)

for p in (TABLES, OUT / "TelcomCI.Report" / "definition" / "pages"):
    p.mkdir(parents=True, exist_ok=True)

def headers(file):
    with (ROOT / file).open(encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))

train_cols = headers("data/processed/telcopeople_train_clean.csv")
test_cols = headers("data/processed/telcopeople_test_clean.csv")
pred_cols = headers("submissions/v08_logreg_s63.csv")

def q(s): return "'" + s.replace("'", "''") + "'"

def m_query(path, table, columns):
    # Types explicitly set after CSV import; empty numeric/date values remain null.
    dates = {"date_reference", "date_naissance", "date_embauche", "date_derniere_promotion", "date_derniere_absence"}
    ints = {"target", "prediction", "anom_salaire_texte", "anom_date", "anom_codes", "anom_libelles"}
    nums = {"salaire_mensuel", "salaire_12m_avant", "reference_salaire_grade", "performance_actuelle", "performance_precedente", "engagement_actuel", "engagement_precedent", "taille_departement"}
    nums |= {f"{prefix}_m{i}" for prefix in ("jours_abs", "abs_non_just", "nb_abs") for i in range(1,7)}
    types = []
    for c in columns:
        typ = "type date" if c in dates else "Int64.Type" if c in ints else "type number" if c in nums else "type text"
        types.append('{"' + c.replace('"', '""') + '", ' + typ + "}")
    return f'''let
    Source = Csv.Document(File.Contents(RacineProjet & "\\{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Types = Table.TransformColumnTypes(EnTetes, {{{", ".join(types)}}}, "fr-FR")
in
    Types'''

def table_tmdl(name, cols, relpath):
    lines = [f"table {name}", "\tlineageTag: " + ("f31bb91d-8c4f-48e2-9d46-0c47c0e94031" if name=="RH_Train" else "c4e1ca7b-f5a4-4756-a65d-0e29b6a80221" if name=="RH_Test" else "a8a6eb54-064d-4d99-91f3-7a2427a70f83")]
    for c in cols:
        typ = "dateTime" if c.startswith("date_") else "int64" if c in {"target", "prediction", "anom_salaire_texte", "anom_date", "anom_codes", "anom_libelles"} else "double" if c in {"salaire_mensuel", "salaire_12m_avant", "reference_salaire_grade", "performance_actuelle", "performance_precedente", "engagement_actuel", "engagement_precedent", "taille_departement"} or c.startswith(("jours_abs_", "abs_non_just_", "nb_abs_")) else "string"
        lines += [f"\tcolumn {q(c)}", f"\t\tdataType: {typ}", f"\t\tsourceColumn: {c}"]
        if c == "id": lines += ["\t\tsummarizeBy: none"]
        if c in {"salaire_mensuel", "salaire_12m_avant", "reference_salaire_grade"}: lines += ["\t\tformatString: #,0"]
        if typ == "dateTime": lines += ["\t\tformatString: Short Date"]
    query = m_query(relpath, name, cols)
    lines += ["\tpartition " + name + " = m", "\t\tmode: import", "\t\tsource =", "\t\t\t" + query.replace("\n", "\n\t\t\t")]
    if name == "RH_Train":
        lines += [
            "\tmeasure 'Observations historiques' = COUNTROWS ( RH_Train )",
            "\tmeasure 'Départs observés' = SUM ( RH_Train[target] )",
            "\tmeasure 'Taux départ 6 mois' = DIVIDE ( [Départs observés], [Observations historiques] )",
            "\t\tformatString: 0.0%",
        ]
    if name == "RH_Test":
        lines += [
            "\tmeasure 'Observations test' = COUNTROWS ( RH_Test )",
            "\tmeasure 'Observations alertées' = CALCULATE ( COUNTROWS ( RH_Test ), Predictions_Test[prediction] = 1 )",
            "\tmeasure 'Non-alertes prédites' = CALCULATE ( COUNTROWS ( RH_Test ), Predictions_Test[prediction] = 0 )",
            "\tmeasure 'Part alertée' = DIVIDE ( [Observations alertées], [Observations test] )",
            "\t\tformatString: 0.0%",
        ]
    return "\n".join(lines) + "\n"

for name, cols, path in [("RH_Train", train_cols, "data/processed/telcopeople_train_clean.csv"), ("RH_Test", test_cols, "data/processed/telcopeople_test_clean.csv"), ("Predictions_Test", pred_cols, "submissions/v08_logreg_s63.csv")]:
    (TABLES / f"{name}.tmdl").write_text(table_tmdl(name, cols, path), encoding="utf-8")

(MODEL / "definition" / "expressions.tmdl").write_text(f'''expression RacineProjet = "{str(ROOT).replace(chr(92), chr(92)*2)}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
    lineageTag: 2c064b08-e9e8-4f5d-b96a-f0f08421807e
''', encoding="utf-8")
(MODEL / "definition" / "relationships.tmdl").write_text('''relationship 2367ce7d-b10c-46e3-9b4d-799ec5805d39
    fromColumn: RH_Test.id
    toColumn: Predictions_Test.id
    crossFilteringBehavior: oneDirection
    securityFilteringBehavior: oneDirection
''', encoding="utf-8")
(MODEL / "definition" / "model.tmdl").write_text('''model Model
    culture: fr-FR
    defaultPowerBIDataSourceVersion: powerBI_V3
    sourceQueryCulture: fr-FR
    dataAccessOptions
        legacyRedirects
        returnErrorValuesAsNull
''', encoding="utf-8")
(MODEL / "definition.pbism").write_text('{"version":"4.0"}\n', encoding="utf-8")
(OUT / "TelcomCI.pbip").write_text(json.dumps({"version":"1.0","artifacts":[{"report":{"path":"TelcomCI.Report"}}],"settings":{"enableAutoRecovery":True}}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
(OUT / "TelcomCI.SemanticModel" / "definition" / ".platform").write_text(json.dumps({"$schema":"https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Metadata%20Schema/artifactMetadata/1.0.0/schema.json","metadata":{"type":"SemanticModel"},"config":{"version":"1.0","logicalId":"6b51d12d-1d62-4eed-babc-32ba47fe4e21"}},indent=2)+"\n",encoding="utf-8")
(OUT / "TelcomCI.Report" / "definition.pbir").write_text(json.dumps({"version":"4.0","datasetReference":{"byPath":{"path":"../TelcomCI.SemanticModel"}}},indent=2)+"\n",encoding="utf-8")
(OUT / "TelcomCI.Report" / "definition" / "report.json").write_text('{"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/1.2.0/schema.json","themeCollection":{"baseTheme":{"name":"CY24SU10","reportVersionAtImport":"5.61","type":"SharedResources"}},"layoutOptimization":"None"}\n',encoding="utf-8")
(OUT / "TelcomCI.Report" / "definition" / "version.json").write_text('{"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json","version":"2.0.0"}\n',encoding="utf-8")
(OUT / "TelcomCI.Report" / "definition" / "pages" / "pages.json").write_text('{"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json","pageOrder":["ReportSection"],"activePageName":"ReportSection"}\n',encoding="utf-8")
(OUT / "TelcomCI.Report" / "definition" / "pages" / "ReportSection" / "visuals").mkdir(parents=True, exist_ok=True)
(OUT / "TelcomCI.Report" / "definition" / "pages" / "ReportSection" / "page.json").write_text('{"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json","name":"ReportSection","displayName":"Synthèse RH historique","displayOption":"FitToPage","height":720,"width":1280}\n',encoding="utf-8")

measures = '''Observations historiques = COUNTROWS ( RH_Train )
Départs observés = SUM ( RH_Train[target] )
Taux départ 6 mois = DIVIDE ( [Départs observés], [Observations historiques] )
Observations test = COUNTROWS ( RH_Test )
Observations alertées = CALCULATE ( COUNTROWS ( RH_Test ), Predictions_Test[prediction] = 1 )
Non-alertes prédites = CALCULATE ( COUNTROWS ( RH_Test ), Predictions_Test[prediction] = 0 )
Part alertée = DIVIDE ( [Observations alertées], [Observations test] )
Observations avec salaire manquant = COUNTROWS ( FILTER ( RH_Train, ISBLANK ( RH_Train[salaire_mensuel] ) ) )
Lignes avec anomalie = SUM ( RH_Train[anom_salaire_texte] ) + SUM ( RH_Train[anom_date] ) + SUM ( RH_Train[anom_codes] ) + SUM ( RH_Train[anom_libelles] )
'''
(OUT / "Mesures_DAX.dax").write_text(measures, encoding="utf-8")
(OUT / "RAPPORT_POWERBI.md").write_text(f'''# Rapport décisionnel TelcomCI — projet Power BI

Le dossier `TelcomCI.pbip` est un projet Power BI Desktop (format PBIP/PBIR) avec modèle import composé de `RH_Train`, `RH_Test` et `Predictions_Test`. La relation active `RH_Test[id]` → `Predictions_Test[id]` relie la soumission v08. `RH_Train` reste indépendant et seul contient `target`.

## Ouverture

1. Ouvrir `TelcomCI.pbip` dans Power BI Desktop récent.
2. Le paramètre `RacineProjet` pointe initialement vers `{ROOT}`. Le modifier si le projet est déplacé.
3. Actualiser les données. Les sources utilisées sont les deux CSV nettoyés et `submissions/v08_logreg_s63.csv`.
4. Créer les visuels/pages avec le canevas décrit ci-dessous. Le rapport ouvre un modèle prêt à analyser; les pages visuelles ne sont pas préconstruites dans cette livraison.

## Mesures DAX

Les mesures initiales sont dans `Mesures_DAX.dax`. Ajouter chacune via Modélisation > Nouvelle mesure. Formater `Taux départ 6 mois` et `Part alertée` en pourcentage. Elles comptent des observations, pas des personnes uniques.

## Canevas des pages

1. **Synthèse RH historique** — KPI observations, départs et taux; courbe taux par date; histogramme observations/départs; taux par département; tableau par date. Segments date, département, poste, contrat et ville.
2. **Profils et facteurs associés** — taux par poste/département/contrat; matrice département × contrat; ancienneté moyenne contre taux (taille = observations); histogrammes salaire, engagement et performance; départs/non-départs empilés. Les écarts sont descriptifs, sans causalité.
3. **Alertes v08 — test au 31/12/2024** — KPI observations, alertes, part alertée et non-alertes; répartitions par département/poste/contrat; matrice département × poste; tableau filtrable avec ID, département, poste, contrat, salaire, engagement, absences et prédiction; histogrammes d'ancienneté, absences et engagement.
4. **Qualité et complétude** — manquants par colonne, lignes et taux de manque, anomalies par date/source SIRH, observations par date et source. Les colonnes d'anomalies sont des drapeaux 0/1.
5. **Performance du modèle (facultative)** — chiffres documentés dans le README : F1 local 0,322; par date 0,302 / 0,347 / 0,316; F1 public 0,366. Ces jeux et méthodes diffèrent. Pas de mesure de performance sur le test sans étiquette réelle.

## Précautions éditoriales

- Employer « départ observé dans les six mois » pour `target` et « alerte prédite » pour `prediction`.
- Ne pas appeler `prediction` une probabilité. Le CSV n'a pas de score individuel.
- Ne pas afficher ni segmenter le genre; limiter l'accès aux tableaux détaillés individuels.
- Une ligne est une observation à une date de référence. Éviter de sommer des dates comme s'il s'agissait de personnes uniques.
- Ajouter sur la page test le bandeau : « Photo de test au 31/12/2024 — challenge historique, pas un outil de suivi RH actuel ».
''',encoding="utf-8")
print(f"Projet créé : {OUT}")
