# EFC413 Dönem Projesi — Grup 21
**Project 10: Evolutionary Knowledge-Guided Search**

## Proje Özeti
Klasik **A*** arama algoritmasını, **Genetik Algoritma (GA)** ile evrimleştirilen yorumlanabilir sembolik mantıksal kurallarla güçlendirmek (2D Grid Labirent / Engelli Navigasyon ortamında).

### Karşılaştırılacak Yöntemler
1. **Standart A\***
2. **El ile Kurallı A\*** (Handcrafted Rules)
3. **Rastgele Kurallı A\*** (Random Rules)
4. **Evrimleştirilmiş Kurallı A\*** (Evolved Rules - GA)

## Klasör Yapısı
- `AIMA_PROJECTS.docx` — Proje yönergesi
- `AIMA_Proje_ve_Grup_Atamalari_Guncel.xlsx` — Grup atama listesi
- `Grup21_Gorev_Dagilimi_ve_Proje_Plani.html` — 4 kişilik görev dağılımı
- `src/grid_env.py`, `src/astar.py` — Labirent ortamı ve A* (Adım 1)
- `src/rules.py` — Sembolik kurallar, kromozom (`RuleSet`) ve rastgele kural üretimi (Adım 2)
- `src/genetic.py` — Genetik Algoritma ve fitness fonksiyonu (Adım 2)
- `results/evolved_rules.json` — Evrimleşen en iyi kurallar ve nesil geçmişi

## Çalıştırma
Ek paket gerekmez (Python 3.9+).

```bash
python3 src/genetic.py     # kuralları eğitir, results/evolved_rules.json dosyasını yazar
python3 src/test_step2.py  # standart / rastgele / evrimleşmiş karşılaştırması
```

## Kuralları A* ile Kullanma
```python
import random
from astar import astar_search
from genetic import load_evolved_rules
from rules import RuleSet, random_rule_set

astar_search(maze)                                                        # Standart
astar_search(maze, RuleSet.from_dict({"hedef_yonu": 2, "cikmaz_sokak": -3}))  # El ile
astar_search(maze, random_rule_set(random.Random(1)))                     # Rastgele
astar_search(maze, load_evolved_rules())                                  # Evrimleşmiş
```
Ağırlıklar -3 ile +3 arasındadır: pozitif öncelik, negatif ceza, 0 pasif. `load_evolved_rules().describe()` kuralları okunabilir listeler.
Eğitim haritaları 1000–1011 seed'lerini kullanır; test haritalarında 1000'den küçük seed kullanın.
