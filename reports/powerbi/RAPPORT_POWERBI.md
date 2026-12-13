# Rapport décisionnel TelcomCI — projet Power BI

Le dossier `TelcomCI.pbip` est un projet Power BI Desktop (format PBIP/PBIR) avec modèle import composé de `RH_Train`, `RH_Test` et `Predictions_Test`. La relation active `RH_Test[id]` → `Predictions_Test[id]` relie la soumission v08. `RH_Train` reste indépendant et seul contient `target`.

## Ouverture

1. Ouvrir `TelcomCI.pbip` dans Power BI Desktop récent.
2. Le paramètre `RacineProjet` pointe initialement vers `D:\IDSI\SEMESTRE_3\PROJET DATA\telcomci-challenge`. Le modifier si le projet est déplacé.
3. Actualiser les données. Les sources utilisées sont les deux CSV nettoyés et `submissions/v08_logreg_s63.csv`.
4. Le rapport comprend cinq pages : synthèse historique, profils descriptifs, alertes de test, qualité des données et performance de validation.

## Mesures DAX

Les mesures initiales sont dans `Mesures_DAX.dax`. Ajouter chacune via Modélisation > Nouvelle mesure. Formater `Taux départ 6 mois` et `Part alertée` en pourcentage. Elles comptent des observations, pas des personnes uniques.

## Canevas des pages

1. **Synthèse RH historique** — page construite avec titre, segments date/département/poste/contrat/ville, quatre cartes KPI, courbe du taux par date, histogramme groupé observations/départs, barres du taux par département et tableau de synthèse par date.
2. **Profils et facteurs associés** — taux par poste/département/contrat; matrice département × contrat; ancienneté moyenne contre taux (taille = observations); distributions de salaire, engagement et performance comparées par `target`. Les écarts sont descriptifs, sans causalité.
3. **Alertes v08 — test au 31/12/2024** — KPI observations, alertes, part alertée et non-alertes; répartitions par département/poste/contrat; matrice département × poste; tableau filtrable avec ID, département, poste, contrat, salaire, engagement, absences récentes et prédiction; répartitions selon ancienneté et absences récentes.
4. **Qualité et complétude** — manquants par colonne, lignes et taux de manque, anomalies par date/source SIRH, observations par date et source. Les manquants sont un instantané calculé depuis le CSV historique au moment de la création; régénérer `Qualite_Colonnes.csv` si le fichier source change. Les colonnes d'anomalies sont des drapeaux 0/1.
5. **Performance du modèle** — résultats v08 documentés dans le README : F1 local 0,322; plis temporels 0,302 / 0,347 / 0,316; F1 public 0,366. Ces jeux et méthodes diffèrent. Pas de mesure de performance sur le test sans étiquette réelle.

## Précautions éditoriales

- Employer « départ observé dans les six mois » pour `target` et « alerte prédite » pour `prediction`.
- Ne pas appeler `prediction` une probabilité. Le CSV n'a pas de score individuel.
- Ne pas afficher ni segmenter le genre; limiter l'accès aux tableaux détaillés individuels.
- Une ligne est une observation à une date de référence. Éviter de sommer des dates comme s'il s'agissait de personnes uniques.
- Ajouter sur la page test le bandeau : « Photo de test au 31/12/2024 — challenge historique, pas un outil de suivi RH actuel ».
