# Batch Processing & Pause/Resume Guide

## Overview

Le scraper a été amélioré pour supporter un workflow de **pause/resume** avec gestion des URLs échouées. Cela permet de:
1. ✅ Scraper les produits normalement
2. 💾 Tracker automatiquement les URLs réussies et échouées
3. ⏸️ Pausser le scraping à tout moment
4. ▶️ Reprendre le scraping depuis les URLs échouées

## Configuration

### Headless Mode (Par défaut)
Le mode `headless = True` est maintenant activé par défaut pour une exécution en production sans interface graphique. Pour le désactiver pendant le développement:
```bash
python main.py --headless False
```

Note: Actuellement, `--headless False` ne fonctionne pas en CLI. Modifiez plutôt `settings.py` directement.

## Workflow Standard

### 1. Scraper normalement
```bash
python main.py --products
```

Cela va:
- Scraper tous les produits de la catégorie configurée
- Créer `data/output/fragrance_products.csv` avec tous les produits
- Créer `data/output/fragrance_processed_urls.csv` avec les URLs réussies
- Créer `data/output/fragrance_failed_urls.csv` (si des URLs ont échoué)

### 2. Reprendre depuis les URLs échouées
Si certaines URLs ont échoué lors du scraping initial:

```bash
python main.py --resume-failed
```

Cela va:
- Charger les URLs depuis `fragrance_failed_urls.csv`
- Les re-scraper par **batch** de 10 (par défaut)
- Mettre à jour les fichiers `processed_urls.csv` et `failed_urls.csv`

### 3. Configurer la taille des batches
Pour traiter 20 URLs à la fois:
```bash
python main.py --resume-failed --batch-size 20
```

## Structure des fichiers exportés

### `fragrance_products.csv`
Le fichier CSV standard avec toutes les informations des produits:
- `id, url, sku, brand, name, price, image_url`

### `fragrance_processed_urls.csv` (NOUVEAU)
Une liste des URLs de produits qui ont été **scrappées avec succès**:
```
url
https://www.macys.com/shop/product/...
https://www.macys.com/shop/product/...
```

Utile pour:
- Vérifier quels produits ont été traités
- Éviter les doublons lors de futures analyses
- Auditer le scraping

### `fragrance_failed_urls.csv` (NOUVEAU)
Une liste des URLs de produits qui ont **échoué** lors du scraping:
```
url
https://www.macys.com/shop/product/... (timeout)
https://www.macys.com/shop/product/... (selector error)
```

Utile pour:
- Re-scraper uniquement les erreurs
- Analyser les problèmes récurrents
- Reprendre une session interrompue

## Exemples pratiques

### Scénario 1: Scraping initial avec pause possible
```bash
# Premier lancement
python main.py --products --batch-size 50

# Attendez un moment, puis si vous stoppez avec Ctrl+C:
# Les données scrapées jusqu'au moment de l'interruption 
# sont sauvegardées dans processed_urls.csv et failed_urls.csv
```

### Scénario 2: Reprendre depuis les URL échouées
```bash
# Après un scraping initial qui a eu des erreurs
python main.py --resume-failed

# Cela va automatiquement:
# 1. Charger fragrance_failed_urls.csv
# 2. Filtrer les URLs déjà réussies (depuis processed_urls.csv)
# 3. Relancer le scraping des URLs ratées par batch
# 4. Mettre à jour les fichiers CSV
```

### Scénario 3: Headless mode avec faible concurrence
```bash
python main.py --products --concurrency 1 --batch-size 5
```

## Architecture technique

### Settings (`config/settings.py`)
Nouvelles propriétés:
- `headless: bool = True` - Mode headless par défaut
- `batch_size: int = 10` - Taille des batches pour pause/resume
- `resume_from_failed: bool = False` - Flag pour mode de reprise

### Exporter (`data/exporter.py`)
Nouvelles méthodes:
- `export_processed_urls(category, urls)` - Exporte les URLs réussies
- `export_failed_urls(category, urls)` - Exporte les URLs échouées
- `load_urls_from_csv(filepath)` - Charge les URLs depuis un CSV

### Pipeline (`scraper/pipeline.py`)
Modifications:
- Après scraper les produits, extrait les URLs réussies
- Exporte les URLs réussies dans `<category>_processed_urls.csv`

### Batch Processor (`scraper/batch_processor.py`)
Nouveau module pour:
- Charger les URLs échouées
- Traiter par batch avec pause/resume
- Tracker les succès/échecs
- Exporter les résultats progressivement

## Commandes CLI disponibles

```
--url URL                    : Base URL (défaut: https://www.macys.com)
--headless                   : Mode headless (défaut: True)
--concurrency N              : Catégories en parallèle (défaut: 2)
--min-delay SECONDS          : Délai min entre requêtes (défaut: 1.0)
--max-delay SECONDS          : Délai max entre requêtes (défaut: 3.0)
--log-level LEVEL            : Verbosité (DEBUG|INFO|WARNING|ERROR)
--max-products N             : Max produits/catégorie (0=tous)
--max-pages N                : Max pages/catégorie (0=toutes)
--products                   : Scraper produits uniquement
--reviews                    : Scraper avis uniquement
--resume-failed              : Re-scraper URLs échouées
--batch-size N               : Taille des batches (défaut: 10)
```

## Troubleshooting

### Q: Comment voir ce qui a échoué?
R: Consultez `fragrance_failed_urls.csv`. Vous pouvez aussi voir les erreurs dans les logs.

### Q: Les URLs traitées avec succès sont-elles supprimées de failed_urls.csv?
R: Oui, le batch processor filtre automatiquement les URLs déjà traitées avant de les reprendre.

### Q: Puis-je combiner `--products` et `--resume-failed`?
R: Non, `--resume-failed` est un mode exclusif. Pour un scraping normal, utilisez seulement `--products`.

### Q: Que se passe-t-il si le scraping s'arrête à mi-chemin?
R: Les données déjà scrapées sont sauvegardées dans les fichiers CSV. Lors du prochain lancement avec `--resume-failed`, seules les URLs échouées seront re-scrapées.

## Prochaines étapes

Potentielles améliorations futures:
- [ ] Support pour plusieurs catégories dans `--resume-failed`
- [ ] Dashboard web pour visualiser progress
- [ ] Statistiques détaillées par type d'erreur
- [ ] API pour intégration externe
