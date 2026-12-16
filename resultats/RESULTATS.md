# Résultats du projet IDS intelligent

Journal de référence des résultats obtenus jusqu'au 2026-12-15. À conserver dans `resultats\` : le rapport sera rédigé à partir de ce fichier.

## 1. Architecture

| Niveau | Modèle | Rôle |
|---|---|---|
| 1 | XGBoost (binaire) | Détecte une attaque, avec un seuil de décision réglable |
| 2 | LightGBM (multi-classes) | Identifie le type d'attaque, entraîné sur les attaques seules |
| 3 | Isolation Forest | Détecte des anomalies, entraîné sur le trafic normal seul |

Datasets : **Edge-IIoTset** (entraînement principal) et **CICIoT2023** (second dataset). Random Forest écarté sur conseil de l'encadrant.

## 2. Edge-IIoTset

- Volume : 2 218 386 flux, 38 features numériques, 15 classes. Train 1 774 708, test 443 678 (split aléatoire stratifié 80/20, `random_state=42`).
- Colonnes exclues : IP, timestamps, payloads et champs textuels bruts (HTTP, MQTT, `tcp.payload`, etc.).

### 2.1 XGBoost binaire (échantillon de 300 000 lignes, split aléatoire)

| Accuracy | ROC-AUC | FPR | FNR |
|---|---|---|---|
| 99,55 % | 99,98 % | 0,032 % (14 FP) | 1,585 % (258 FN) |

### 2.2 Attaques inconnues (MITM, Fingerprinting et Ransomware retirés de l'entraînement)

| Famille | Recall | Échantillons |
|---|---|---|
| MITM | 94,25 % | 400 |
| Fingerprinting | 75,42 % | 1 001 |
| Ransomware | 91,01 % | 10 925 |

Recall global 89,85 %, FPR 0,04 % (20 faux positifs sur 50 000 flux normaux disjoints de l'entraînement).
Attention : le résultat MITM n'est **pas stable** (voir 2.5 : moyenne de 7,9 % sur 5 seeds).

### 2.3 LightGBM

| Essai | Accuracy | Macro F1 | Remarque |
|---|---|---|---|
| Multi-classes avec `class_weight="balanced"`, trafic normal inclus | 31,9 % | 0,14 | Échec : classes très déséquilibrées (1,29 M de Normal contre 320 MITM) |
| Attaques seules, `learning_rate=0.05`, `min_child_samples=100`, `reg_lambda=1` | 94,5 % | 0,920 | 120 549 échantillons de test |

### 2.4 Pipeline complet (XGBoost, puis LightGBM)

Accuracy **98,2 %**, macro F1 **0,924**, FPR **0,05 %**, FNR **1,574 %**.

| Classe | F1 | Classe | F1 |
|---|---|---|---|
| Backdoor | 0,971 | Port_Scanning | 0,934 |
| DDoS_HTTP | 0,846 | Ransomware | 0,880 |
| DDoS_ICMP | 0,999 | SQL_injection | 0,851 |
| DDoS_TCP | 1,000 | Uploading | 0,911 |
| DDoS_UDP | 1,000 | Vulnerability_scanner | 0,975 |
| Fingerprinting | 0,802 | XSS | 0,849 |
| MITM | 1,000 | Normal | 0,997 |
| Password | 0,839 | | |

Points faibles : Fingerprinting (recall 0,700), XSS (0,741), Password (0,778), Ransomware (0,819).

### 2.5 Isolation Forest (familles inconnues, 5 seeds, seuil fixé sur validation)

Recall en % (moyenne, avec min et max pour l'hybride) ; la ligne Normal donne le FPR.

| Classe | XGBoost seul | Hybride, seuil 0,1 % | Hybride, seuil 0,5 % | Hybride, seuil 1 % |
|---|---|---|---|---|
| MITM | 7,90 (2,5 à 21,0) | 7,90 | **68,65** (59,25 à 97,75) | 80,35 (59,25 à 97,75) |
| Fingerprinting | 75,42 | 75,42 | 75,42 | 78,78 (75,42 à 79,62) |
| Ransomware | 91,01 | 91,01 | 91,01 | 92,86 (91,01 à 93,33) |
| Normal (FPR) | 0,04 | 0,13 | 0,50 | 1,00 |

Conclusion : Isolation Forest apporte un gain réel sur MITM (seuil 0,5 %), aucun sur Ransomware et Fingerprinting. Seuil retenu : 0,5 %. À présenter avec la moyenne et l'intervalle, pas la meilleure seed.

## 3. CICIoT2023

- Source : 309 fichiers CSV (8,94 Go), 34 classes (Benign et 33 attaques). Le label est dans le nom du fichier.
- Échantillon : 300 000 lignes Benign, environ 30 000 par attaque (moins pour les classes rares), soit 1 082 456 lignes. Après suppression de 55 531 doublons : 1 026 925. Test (20 %) : 205 385. Les proportions de classes sont modifiées par l'échantillonnage.
- Fichier : `ciciot2023_sample.pkl`.

### 3.1 Biais de fenêtre

`Number` (nombre de paquets agrégés) vaut **10** pour 15 classes (dont Benign) et **100** pour 19 classes (DoS, DDoS, Mirai). Son importance était de 0,835 dans XGBoost. Retrait de `Number` et `Tot sum` : résultats presque identiques (le modèle utilise alors d'autres features agrégées, `HTTPS` 0,317, `ack_count` 0,116). D'autres colonnes peuvent encore refléter la fenêtre : à signaler dans les limites.

### 3.2 Résultats

| Évaluation | Accuracy | Macro F1 | FPR | FNR |
|---|---|---|---|---|
| 34 classes, avec `Number`, seuil 0,5 | 78,8 % | 0,647 | 8,99 % | 6,74 % |
| 34 classes, sans `Number` ni `Tot sum`, seuil 0,5 | 78,7 % | 0,647 | 8,93 % | 6,80 % |
| 8 familles, seuil 0,5 | 84,4 % | 0,744 | 8,93 % | 6,80 % |
| **34 classes, seuil 1 % (pipeline final)** | 78,8 % | 0,630 | **1,08 %** | **14,06 %** |
| **8 familles, seuil 1 % (pipeline final)** | 83,0 % | 0,707 | 1,08 % | 14,06 % |

### 3.3 Choix du seuil XGBoost (validation sur normal, test)

| Cible FPR | Seuil | FPR test | FNR test |
|---|---|---|---|
| 5 % | 0,625 | 5,04 % | 9,06 % |
| 2 % | 0,765 | 2,11 % | 12,13 % |
| **1 %** | **0,836** | **1,08 %** | **14,06 %** |
| 0,5 % | 0,876 | 0,54 % | 15,38 % |

### 3.4 Familles, pipeline final (seuil 1 %)

| Famille | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Benign | 0,743 | 0,989 | 0,849 | 59 883 |
| BruteForce | 0,792 | 0,309 | 0,444 | 2 612 |
| DDoS | 0,897 | 0,910 | 0,904 | 62 680 |
| DoS | 0,730 | 0,699 | 0,714 | 21 653 |
| Mirai | 0,999 | 0,997 | 0,998 | 17 930 |
| Recon | 0,879 | 0,445 | 0,591 | 24 258 |
| Spoofing | 0,952 | 0,746 | 0,837 | 11 422 |
| Web | 0,821 | 0,199 | 0,320 | 4 947 |

Le seuil à 1 % fait surtout perdre les attaques discrètes : recall Recon 0,699 à 0,445, Web 0,312 à 0,199, BruteForce 0,417 à 0,309, Spoofing 0,804 à 0,746. Les attaques volumétriques (DDoS, DoS, Mirai) ne bougent pas.

## 4. Comparaison des deux datasets

| Évaluation | Accuracy (%) | Macro F1 | FPR (%) | FNR (%) |
|---|---|---|---|---|
| Edge-IIoTset, 15 classes (seuil 0,5) | 98,2 | 0,924 | 0,05 | 1,57 |
| CICIoT2023, 34 classes (seuil 1 %) | 78,8 | 0,630 | 1,08 | 14,06 |
| CICIoT2023, 8 familles (seuil 1 %) | 83,0 | 0,707 | 1,08 | 14,06 |

Les modèles d'un dataset ne sont **pas appliqués directement** à l'autre : les features sont différentes (paquets tshark pour Edge-IIoTset, statistiques de fenêtres pour CICIoT2023). Le même protocole a été appliqué aux deux.

## 5. Dashboard

Fichier `dashboard/app.py` (Streamlit), qui rejoue 2 000 flux du jeu de test CICIoT2023 (`dashboard/demo.csv`) : 1 200 alertes, FPR observé 1,01 %, FNR observé 15,08 %. Simulation, pas une capture réseau en direct.

## 6. Limites à citer dans le rapport

- Split **aléatoire** (pas par session ni par période) : résultats probablement optimistes.
- Biais de fenêtre dans CICIoT2023 (10 ou 100 paquets selon la classe).
- Échantillonnage de CICIoT2023 : proportions modifiées, une partie des données non utilisée.
- Test d'attaques inconnues : 3 familles seulement, et MITM instable (400 échantillons).
- Un seul run par configuration pour XGBoost et LightGBM (seules les expériences Isolation Forest ont 5 seeds).
- Les performances ne se transposent pas d'un dataset à l'autre.
- Le trafic du dashboard est rejoué, non capturé.

## 7. Fichiers à conserver (sauvegarde)

| Fichier | Contenu |
|---|---|
| `features.joblib`, `xgb_binaire.joblib`, `lgbm_attaques.joblib` | Pipeline Edge-IIoTset (dossier du notebook) |
| `isolation_forest.joblib` | Isolation Forest et son seuil |
| `pipeline_ciciot2023.joblib` | Pipeline CICIoT2023 (XGBoost, LightGBM, seuil 1 %, features) |
| `ciciot2023_sample.pkl` | Échantillon CICIoT2023 |
| `resultats\` | Tableau comparatif, matrices de confusion, ce fichier |
| `dashboard\app.py`, `dashboard\demo.csv` | Démonstration |
| `01_ids_training.ipynb` | Code et sorties |

Les fichiers `.joblib` dépendent des versions des bibliothèques : note-les avec `pip freeze` (voir la cellule de sauvegarde).

## 8. À faire

- [ ] Labo local (victime, attaquant, Suricata, capture)
- [ ] Extracteur `tshark` identique aux features Edge-IIoTset, validé sur des données connues
- [ ] Comparaison Suricata seul, ML seul et hybride sur les mêmes attaques
- [ ] Dashboard branché sur les alertes du labo
- [ ] Rédaction du rapport
