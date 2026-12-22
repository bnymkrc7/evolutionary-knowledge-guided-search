# EFC413 Dönem Projesi — Grup 21
**Project 10: Evolutionary Knowledge-Guided Search**

## Proje Özeti
Klasik **A\* (A-Star)** arama algoritmasını, **Genetik Algoritma (GA)** ile evrimleştirilen **yorumlanabilir sembolik mantıksal kurallarla** güçlendirmek (2D Grid Labirent / Engelli Navigasyon ortamında). Sembolik kurallar, A\* algoritmasının `f(n) = g(n) + h(n)` birincil önceliğine müdahale etmeden yalnızca eşit maliyetli düğümler arasında **eşitlik bozma (tie-breaking)** aşamasında kullanılır; böylece **en kısa yol garantisi (optimalite) %100 korunurken** genişletilen düğüm sayısı önemli ölçüde azaltılır.

### Karşılaştırılan 4 Yöntem
1. **Standart A\*** (Klasik Manhattan sezgiseli, kural yok)
2. **El ile Kurallı A\*** (*Handcrafted Rules* — uzman sezgisiyle atanmış ağırlıklar)
3. **Rastgele Kurallı A\*** (*Random Rules* — 10 bağımsız rastgele kural setinin ortalaması, kontrol grubu)
4. **Evrimleştirilmiş Kurallı A\*** (*Evolved Rules / GA* — Genetik Algoritma ile öğrenilmiş ağırlıklar)

## Klasör Yapısı
```text
.
├── Grup21_Gorev_Dagilimi_ve_Proje_Plani.html  # 4 kişilik görev dağılımı ve proje planı
├── RAPOR_VE_SUNUM.md                          # Proje raporu, literatür taraması ve 5 dk sunum planı
├── README.md                                  # Proje dokümantasyonu ve çalıştırma kılavuzu
├── src/
│   ├── grid_env.py        # 2D Grid Labirent ortamı ve çözülebilir harita üretici (Adım 1)
│   ├── astar.py           # Standart A* ve kural destekli tie-breaking A* araması (Adım 1)
│   ├── test_step1.py      # Ortam ve Standart A* temel doğrulama testi (Adım 1)
│   ├── rules.py           # 6 sembolik kural, kromozom (RuleSet) ve rastgele kural üretimi (Adım 2)
│   ├── genetic.py         # Genetik Algoritma (GA) döngüsü ve fitness fonksiyonu (Adım 2)
│   ├── test_step2.py      # Görülmemiş haritalarda optimalite ve düğüm sayısı testi (Adım 2)
│   └── run_experiments.py # 4 yöntemin tam deneysel karşılaştırması, JSON kaydı ve görsel üretimi (Adım 3–4)
└── results/
    ├── evolved_rules.json       # Evrimleşen en iyi kurallar, GA ayarları ve nesil geçmişi
    ├── experiment_results.json  # Eğitim ve 4 görülmemiş test grubunun kesin deney metrikleri
    ├── comparison_charts.png    # 4 yöntemin düğüm karşılaştırması ve GA yakınsama eğrisi
    └── maze_comparison.png      # Görülmemiş haritada Standart A* vs. Evrimsel (GA) A* görselleştirmesi
```

## Gereksinimler ve Bağımlılıklar
- **Çekirdek Algoritmalar (`grid_env.py`, `astar.py`, `rules.py`, `genetic.py`, `test_step1.py`, `test_step2.py`):** Yalnızca standart kütüphaneyi kullanır, **ek paket gerektirmez (Python 3.9+)**.
- **Deney Görselleri (`run_experiments.py` grafik çıktıları):** Karşılaştırma grafiklerinin (`results/comparison_charts.png`) ve örnek labirent görselinin (`results/maze_comparison.png`) üretimi için **`matplotlib`** paketi gereklidir:
  ```bash
  python3 -m pip install matplotlib
  ```
  *(Not: `matplotlib` kurulu olmasa bile `run_experiments.py` konsol tablolarını ve `results/experiment_results.json` çıktısını hatasız üretir.)*

## Çalıştırma Komutları
Proje kök dizininden aşağıdaki komutları sırasıyla çalıştırabilirsiniz (sisteminize göre `python3` veya `python` kullanın):

```bash
# 1. Adım 1 doğrulama testi (15x15 örnek labirent ve ASCII yol çıktısı)
python3 src/test_step1.py

# 2. (İsteğe bağlı) GA ile kuralları sıfırdan eğitir ve results/evolved_rules.json dosyasını günceller
python3 src/genetic.py

# 3. Adım 2 optimalite ve görülmemiş 50 harita doğrulama testi
python3 src/test_step2.py

# 4. Tam deney paketi: Eğitim (seed 1000–1011) + 4 görülmemiş test grubu (seed 0–49) tablolarını basar,
#    results/experiment_results.json, results/comparison_charts.png ve results/maze_comparison.png üretir
python3 src/run_experiments.py
```

## Kuralları Kod İçinde A\* ile Kullanma
```python
import random
from astar import astar_search
from genetic import load_evolved_rules
from grid_env import GridMaze
from rules import RuleSet, random_rule_set

maze = GridMaze(width=30, height=30, obstacle_prob=0.30, seed=3)

astar_search(maze)                                                           # 1. Standart A*
astar_search(maze, RuleSet.from_dict({"hedef_yonu": 2, "cikmaz_sokak": -2})) # 2. El ile Kurallı A*
astar_search(maze, random_rule_set(random.Random(7)))                        # 3. Rastgele Kurallı A*
astar_search(maze, load_evolved_rules())                                     # 4. Evrimsel (GA) Kurallı A*
```
- Kural ağırlıkları `[-3, +3]` aralığında tam sayılardır: **pozitif** öncelik verir, **negatif** ceza verir, **0** kuralı pasif bırakır.
- `load_evolved_rules().describe()` çağrısı evrimleşen kuralları mutlak önem sırasına göre insan tarafından okunabilir biçimde listeler.
- Eğitim haritaları `1000–1011` seed aralığını kullanır; görülmemiş (unfamiliar) test değerlendirmelerinde `1000`'den küçük seed'ler (`0–49`) kullanılır.
