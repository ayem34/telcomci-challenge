# Tutoriel Power BI — Page 1 : Synthèse RH historique

Ce tutoriel construit la première page du rapport à partir du projet `TelcomCI.pbip`. Il couvre le chargement des données, les mesures, les segments, les visuels et leur vérification. Il s'adresse à Power BI Desktop en français; selon la version, le volet de construction peut s'appeler **Visualisations**, **Créer un visuel** ou **Données**.

## Résultat attendu

Une page filtrable qui résume l'historique du train : observations, départs constatés dans les six mois, taux de départ, population observée à la dernière date retenue, tendances par date et variations descriptives par département. Une observation correspond à une ligne salarié-date; les effectifs agrégés entre dates ne sont pas des personnes uniques.

Les données de ce dépôt donnent les repères suivants lorsque tous les filtres sont effacés : **5 444 observations**, **552 départs observés**, soit **10,14 %**. Le dernier instantané historique est le **30/06/2024**, avec **1 314 observations**. Les dates disponibles et taux correspondants sont : 30/06/2022 (10,0 %), 31/12/2022 (10,2 %), 30/06/2023 (9,8 %), 31/12/2023 (10,9 %), 30/06/2024 (9,8 %). Ces chiffres décrivent le train, pas le test.

## 1. Ouvrir le projet et actualiser les données

1. Dans l'Explorateur de fichiers, ouvrir `reports/powerbi/TelcomCI.pbip` avec Power BI Desktop.
2. Si Power BI signale des sources introuvables, ouvrir **Transformer les données** puis **Gérer les paramètres**. Modifier `RacineProjet` pour qu'il contienne le chemin absolu du dossier racine du dépôt, celui qui contient `data`, `submissions` et `src`.
3. Dans Power Query, vérifier les requêtes `RH_Train`, `RH_Test` et `Predictions_Test`. Pour cette page, seul `RH_Train` est utilisé.
4. Vérifier que `RH_Train[date_reference]` est de type **Date**, `RH_Train[target]` de type **Nombre entier**, et que les champs département/poste/contrat/ville sont en **Texte**. Choisir **Fermer et appliquer**, puis **Actualiser** si nécessaire.
5. Dans la vue **Modèle**, vérifier que `RH_Train` est indépendante de `RH_Test` et de `Predictions_Test`. Ne créez pas de relation entre train et test.

## 2. Créer les mesures de la page

Dans le ruban **Modélisation**, choisir **Nouvelle mesure**. Ajouter les mesures une par une dans la table `RH_Train` (sélectionner la table avant de créer la mesure). Les formules exactes sont aussi fournies dans `Mesures_DAX.dax`.

```dax
Observations historiques =
COUNTROWS ( RH_Train )

Départs observés =
SUM ( RH_Train[target] )

Taux départ 6 mois =
DIVIDE ( [Départs observés], [Observations historiques] )

Effectif observé dernière date =
VAR DerniereDateVisible =
    MAXX (
        ALLSELECTED ( RH_Train[date_reference] ),
        RH_Train[date_reference]
    )
RETURN
    CALCULATE (
        COUNTROWS ( RH_Train ),
        REMOVEFILTERS ( RH_Train[date_reference] ),
        RH_Train[date_reference] = DerniereDateVisible
    )
```

Après création :

- Sélectionner `Taux départ 6 mois`, puis dans **Outils de mesure** choisir le format **Pourcentage** et une décimale.
- Formater `Observations historiques`, `Départs observés` et `Effectif observé dernière date` en nombre entier avec séparateur de milliers.
- Le taux respecte le contexte de filtre. La mesure d'effectif compte les observations à la date la plus récente encore incluse dans le segment de date; les filtres poste, contrat, département et ville restent appliqués.

## 3. Préparer la page et sa mise en page

1. En bas de Power BI, renommer la page en **Synthèse RH historique**.
2. Ouvrir **Format de page** (cliquer sur une zone vide du canevas) et régler la taille sur **16:9**.
3. Dans le ruban **Affichage**, activer **Quadrillage** et **Aligner sur la grille** pendant la construction.
4. Réserver un bandeau supérieur pour le titre et le contexte, une ligne de segments sous le titre, une ligne de quatre cartes KPI, puis deux rangées de graphiques/tableau.
5. Insérer une zone de texte en haut : **Historique — départ observé dans les six mois**. Ajouter en dessous : **Une ligne = une observation salarié-date; la page décrit le train historique.**

Disposition conseillée sur une page 16:9 :

| Zone | Contenu |
|---|---|
| Haut | Titre et bandeau de contexte |
| Sous le titre | Segments date, département, poste, contrat, ville |
| Ligne KPI | Observations, départs observés, taux, effectif à la dernière date |
| Rangée centrale | Courbe de taux par date; histogramme observations et départs par date |
| Rangée basse | Taux par département; tableau de synthèse par date |

## 4. Ajouter les filtres (segments)

Créer cinq segments. Pour chacun, cliquer sur une zone vide, choisir le visuel **Segment**, puis glisser le champ indiqué dans le compartiment **Champ** ou **Données** du visuel :

1. `RH_Train[date_reference]` — dans le menu du segment, choisir le type **Entre** pour filtrer une période. Comme il n'y a que cinq dates de référence, le mode **Liste déroulante** peut aussi être plus compact.
2. `RH_Train[departement]` — liste déroulante.
3. `RH_Train[poste]` — liste déroulante.
4. `RH_Train[contrat]` — liste déroulante.
5. `RH_Train[ville_affectation]` — liste déroulante.

Placer les segments sur une ligne si possible. Dans le menu **Format** du segment, activer la recherche pour les catégories longues. Dans le ruban **Format**, utiliser **Modifier les interactions** pour vérifier que chaque segment filtre les KPI, les deux graphiques et le tableau. Ajouter un bouton **Effacer toutes les sélections** (ruban **Insérer** > **Boutons** > **Réinitialiser**) si cette option est disponible dans la version installée; sinon, conserver l'icône d'effacement native de chaque segment.

## 5. Construire les quatre cartes KPI

Pour chaque carte, sélectionner le visuel **Carte** (nouvelle carte ou carte classique), puis glisser une mesure dans son compartiment de données. Donner à chaque carte le titre ci-dessous dans **Format du visuel** > **Général** > **Titre**.

| Titre de carte | Mesure | Valeur de contrôle sans filtre |
|---|---|---:|
| Observations historiques | `[Observations historiques]` | 5 444 |
| Départs observés à 6 mois | `[Départs observés]` | 552 |
| Taux de départ à 6 mois | `[Taux départ 6 mois]` | 10,1 % |
| Observations à la dernière date sélectionnée | `[Effectif observé dernière date]` | 1 314 |

Utiliser une taille de valeur homogène, afficher le séparateur de milliers et éviter les décimales sur les effectifs. La dernière carte ne doit pas s'intituler « salariés uniques » : elle représente les observations de la dernière date historique retenue.

## 6. Créer la courbe du taux de départ par date

1. Cliquer sur une zone libre et choisir **Graphique en courbes**.
2. Glisser `RH_Train[date_reference]` sur l'axe X. Si Power BI ajoute automatiquement une hiérarchie de date, choisir **date_reference** (la date simple), et non **Hiérarchie de dates**.
3. Glisser `[Taux départ 6 mois]` dans **Axe Y** / **Valeurs**.
4. Dans le volet **Format du visuel**, nommer le titre **Taux de départ observé par date de référence**. Formater l'axe Y en pourcentage, avec une échelle lisible (par exemple 0–15 % si l'option de bornes est disponible) et afficher les marqueurs pour rendre visibles les cinq dates.
5. Vérifier que les points affichent environ 10,0 %, 10,2 %, 9,8 %, 10,9 % et 9,8 % dans l'ordre chronologique.

Garder les dates dans l'ordre chronologique. Ne pas afficher de courbe de tendance causale; ces taux sont des observations historiques descriptives.

## 7. Créer l'histogramme observations / départs par date

1. Choisir **Histogramme en colonnes groupées**.
2. Mettre `RH_Train[date_reference]` dans **Axe X** (champ date simple, sans hiérarchie).
3. Mettre `[Observations historiques]` puis `[Départs observés]` dans **Axe Y** / **Valeurs**.
4. Titrer **Observations et départs observés par date**. Renommer les séries si nécessaire pour éviter les libellés de mesure trop longs.
5. Activer les étiquettes de données si elles restent lisibles; régler les unités d'affichage sur **Aucune** afin d'afficher 873 plutôt que 0,9 K.

Les séries n'ont pas la même échelle. C'est normal pour comparer les volumes, mais les départs seront visuellement plus faibles. Le graphique de taux séparé est celui à utiliser pour comparer les proportions. Ne pas utiliser d'axe secondaire ici.

## 8. Créer les barres horizontales du taux par département

1. Choisir **Graphique en barres groupées** (barres horizontales).
2. Mettre `RH_Train[departement]` dans l'axe des catégories et `[Taux départ 6 mois]` dans les valeurs.
3. Trier le visuel par `[Taux départ 6 mois]`, ordre décroissant.
4. Titrer **Taux de départ observé par département**; formater les valeurs en pourcentage et activer les étiquettes de données.
5. Ajouter `[Observations historiques]` aux info-bulles pour montrer le volume sous-jacent au survol. Si des catégories ont très peu d'observations après filtrage, interpréter leur taux avec prudence.

Ne pas convertir ces écarts descriptifs en explication de départ ou en recommandation de décision RH. La page ne démontre aucune causalité.

## 9. Créer le tableau de synthèse

1. Choisir le visuel **Tableau**.
2. Ajouter, dans cet ordre, `RH_Train[date_reference]`, `[Observations historiques]`, `[Départs observés]` et `[Taux départ 6 mois]`.
3. Trier par `date_reference` en ordre croissant. Formater la date en format court; garder les deux volumes en entiers et le taux en pourcentage avec une décimale.
4. Titrer **Synthèse par date de référence**. Ajuster les largeurs pour éviter les libellés tronqués.
5. Si souhaité, appliquer une mise en forme conditionnelle discrète à la colonne du taux (couleur de fond graduée). Ne pas coder les groupes comme « bons » ou « mauvais ».

Le tableau résume chaque date et sera recalculé selon les segments département, poste, contrat et ville. Il ne faut pas ajouter la somme des observations de toutes les dates comme « effectif total ».

## 10. Harmoniser le style et vérifier les interactions

1. Choisir une palette sobre : fond clair, texte foncé, une couleur principale pour le taux et une deuxième couleur réservée aux départs. Garder cette codification dans toute la page.
2. Aligner les bords des visuels (ruban **Format** > **Aligner**) et uniformiser les espacements. Garder les titres courts et explicites.
3. Désactiver les interactions qui n'ont pas de sens, si nécessaire; par exemple, un clic sur une barre de département peut filtrer les autres visuels, mais le KPI « dernière date » devrait toujours rester compréhensible dans ce contexte.
4. Tester successivement : aucune sélection; une seule date; une plage de dates; un département; puis une combinaison de département et contrat.
5. Après effacement des filtres, confirmer les repères globaux : 5 444 observations, 552 départs, 10,1 % et 1 314 observations à la dernière date.
6. Enregistrer le PBIP avec **Fichier > Enregistrer**. La page test et ses alertes seront traitées dans une prochaine partie du tutoriel.

## À ne pas faire sur cette page

- Ne pas appeler `target` une prédiction : c'est un départ **observé** dans les six mois.
- Ne pas afficher le genre ni segmenter la page par genre.
- Ne pas sommer des observations de dates différentes en les présentant comme des salariés uniques.
- Ne pas décrire les écarts par département comme des causes.
- Ne pas mélanger les données de test ou les alertes v08 dans cette page historique.

## Références Microsoft

- [Graphiques en courbes Power BI](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-line-chart)
- [Mise en forme conditionnelle des tableaux](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-conditional-table-formatting)
- [Info-bulles des visuels Power BI](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-visual-tooltips)
