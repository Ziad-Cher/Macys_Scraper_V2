# 🎯 Quick Start - Système de Batch Processing

## ✅ Changements Implémentés

### 1. Headless Mode = TRUE (par défaut)
```python
# Anciennement
headless: bool = False  # ❌ Affichait une fenêtre Chrome

# Maintenant  
headless: bool = True   # ✅ Mode automatisé sans UI
```

### 2. Tracking Automatique des URLs ✨
```
Avant:  fragrance_products.csv
Après:  fragrance_products.csv
        fragrance_processed_urls.csv  ← URLs réussies (NOUVEAU)
        fragrance_failed_urls.csv     ← URLs échouées (NOUVEAU)
```

### 3. Approche Batch + Pause/Resume
```python
# Batch Size (configurable)
batch_size: int = 10  # Traiter par batch de 10

# Utilisation
python main.py --batch-size 20  # Personnaliser la taille
```

---

## 🚀 Utilisation Immédiate

### Scraping Normal (avec auto-tracking)
```bash
python main.py --products
```
**Résultat**: Les fichiers `processed_urls.csv` et `failed_urls.csv` sont générés automatiquement.

### Re-scraper les Échouées
```bash
python main.py --resume-failed
```
**Résultat**: Les URLs échouées sont relancées par batch, les fichiers sont mis à jour.

### Configuration Fine
```bash
# Scraping normal avec 50 produits par batch
python main.py --products --batch-size 50

# Reprise des échouées avec 20 par batch
python main.py --resume-failed --batch-size 20
```

---

## 📁 Fichiers CSV Générés

### fragrance_processed_urls.csv
```csv
url
https://www.macys.com/shop/product/sku123
https://www.macys.com/shop/product/sku456
https://www.macys.com/shop/product/sku789
```
→ **À utiliser pour**: Vérifier quels produits ont été traités

### fragrance_failed_urls.csv
```csv
url
https://www.macys.com/shop/product/skuXXX  (timeout)
https://www.macys.com/shop/product/skuYYY  (404)
```
→ **À utiliser pour**: Re-scraper uniquement les erreurs

---

## � Workflow Détaillé

```
┌─────────────────────────────────────────────────────────┐
│                   SCRAPING INITIAL                      │
│          python main.py --products                      │
└────────┬────────────────────────────────────────────────┘
         │
         ├─→ Scrape pages → Extract products
         │
         ├─→ Collect URLs successfully scraped
         │   ↓
         │   Export: fragrance_processed_urls.csv
         │
         └─→ Track any failures
             ↓
             Export: fragrance_failed_urls.csv

┌─────────────────────────────────────────────────────────┐
│              RESUME FAILED URLS (optionnel)             │
│          python main.py --resume-failed                 │
└────────┬────────────────────────────────────────────────┘
         │
         ├─→ Load failed URLs
         │   ↓
         │   Filter: Remove already processed
         │
         ├─→ Process by batch (default: 10)
         │   ├─ Batch 1 (10 URLs)
         │   ├─ Batch 2 (10 URLs)
         │   └─ ...
         │
         ├─→ Update successful
         │   ↓
         │   processed_urls.csv (add new successes)
         │
         └─→ Update still failing
             ↓
             failed_urls.csv (update failures)
```

---

## � Configuration Avancée

### Ajuster la Taille des Batches
```bash
# Batches petits (plus de pauses)
python main.py --resume-failed --batch-size 5

# Batches moyens (équilibre)
python main.py --resume-failed --batch-size 10  # défaut

# Batches grands (moins d'interruptions)
python main.py --resume-failed --batch-size 50
```

### Combiner Options
```bash
# Scraping avec faible concurrence + batches
python main.py --products --concurrency 1 --batch-size 10

# Avec logs détaillés
python main.py --products --log-level DEBUG --batch-size 20

# Production: rapide mais stable
python main.py --products --headless --batch-size 30 --log-level INFO
```

---

## ✨ Avantages

| Feature | Avant | Après |
|---------|-------|-------|
| **Mode Headless** | ❌ GUI par défaut | ✅ Headless par défaut |
| **Tracking des URLs** | ❌ Non | ✅ Automatique |
| **Gestion des erreurs** | ❌ Tout ou rien | ✅ Batch + Retry |
| **Pause/Resume** | ❌ Non supporté | ✅ Supporté nativement |
| **Batch Processing** | ❌ Non | ✅ Configurable |
| **Reprise intelligente** | ❌ Relancer tout | ✅ Relancer juste les échouées |

---

## 📚 Documentation Complète

- **[BATCH_PROCESSING.md](BATCH_PROCESSING.md)** - Guide détaillé d'utilisation
- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** - Résumé technique
- **[CHANGELOG.md](CHANGELOG.md)** - Tous les changements
- **[main.py](main.py)** - Aide CLI: `python main.py --help`

---

## ⚡ Cas d'Usage

### Cas 1: Internet Instable
```bash
# Lancer le scraping par batch
python main.py --products --batch-size 20

# Si interruption, relancer les échouées
python main.py --resume-failed --batch-size 20
```

### Cas 2: Grand Volume de Produits
```bash
# Scraper par petits batch pour éviter les timeouts
python main.py --products --batch-size 5 --min-delay 2 --max-delay 4

# Re-tenter les échouées
python main.py --resume-failed --batch-size 10
```

### Cas 3: Testing/Développement
```bash
# Scraper juste quelques produits
python main.py --products --max-products 10 --log-level DEBUG

# Vérifier les résultats
cat data/output/fragrance_processed_urls.csv
cat data/output/fragrance_failed_urls.csv
```

---

## 🐛 Troubleshooting

**Q: Comment savoir si des URLs ont échoué?**  
R: Vérifiez le fichier `fragrance_failed_urls.csv` dans `data/output/`

**Q: Les URLs déjà traitées vont-elles être re-scrapées?**  
R: Non, le `--resume-failed` filtre automatiquement les URLs déjà dans `processed_urls.csv`

**Q: Puis-je changer le batch size à mi-run?**  
R: Oui! Le batch size est juste une configuration. `--resume-failed` reprendra depuis le dernier état.

**Q: Comment forcer le headless OFF pour développement?**  
R: Modifiez dans `config/settings.py`: `headless: bool = False`

---

**✅ Prêt à utiliser!**
