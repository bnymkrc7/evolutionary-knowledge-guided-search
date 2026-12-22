# EFC413 Dönem Projesi Raporu ve 5 Dakikalık Sunum Taslağı
**Grup 21 — Project 10: Evolutionary Knowledge-Guided Search**

---

## 1. Proje Özeti ve Amaç
Klasik **A\* (A-Star)** arama algoritması, en kısa yolu garanti etmesine rağmen büyük veya engelli haritalarda çok fazla düğüm genişletebilmektedir. Bu projede A\* algoritmasını, **Genetik Algoritma (GA)** ile evrimleştirilen **yorumlanabilir sembolik mantıksal kurallarla** güçlendirdik. Kurallar, A\*'ın optimalitesini bozmadan yalnızca eşitlik bozma (tie-breaking) ve düğüm önceliklendirme aşamasında kullanılmıştır.

## 2. Yöntem
- **Ortam:** 2D Grid Labirent / Engelli Navigasyon (`src/grid_env.py`).
- **Arama:** Manhattan mesafeli Standart A\* (`src/astar.py`).
- **Sembolik Bilgi Tabanı (`src/rules.py`):** 6 adet yorumlanabilir kural (`hedef_yonu`, `ana_eksen`, `cikmaz_sokak`, `acik_alan`, `hedef_yonu_kapali`, `hedefe_yakinlik`).
- **Evrimsel Öğrenme (`src/genetic.py`):** 30 bireyli popülasyon, 25 nesil, turnuva seçilimi, elitizm, çaprazlama ve mutasyon ile kural ağırlıkları `[-3, +3]` aralığında evrimleştirildi.

## 3. Evrimleşen En İyi Kurallar (Yorumlanabilirlik)
- `cikmaz_sokak`: **-3** (Çıkmaz sokağa girmekten güçlü şekilde kaçın)
- `hedef_yonu_kapali`: **-3** (Hedef yönü kapalı olan hücrelerden kaçın)
- `ana_eksen`: **+2** (Hedefe en uzak kalınan eksende ilerlemeye öncelik ver)
- `hedefe_yakinlik`: **+2** (Hedefe yakınlaşan adımlara öncelik ver)
- `hedef_yonu`: **+1**, `acik_alan`: **+1**

## 4. 5 Dakikalık Sunum Akışı (Önerilen 6 Slayt)
1. **Slayt 1 (30 sn):** Başlık, Grup 21, Problem Tanımı (A\* neden bazen çok düğüm genişletir?).
2. **Slayt 2 (45 sn):** Çözüm Fikri — A\* + Evrimsel Sembolik Kurallar (Optimaliteyi koruyarak tie-breaking).
3. **Slayt 3 (60 sn):** Sembolik Kurallar ve GA Mimarisi (6 kural, kromozom yapısı, fitness fonksiyonu).
4. **Slayt 4 (60 sn):** Evrimleşen Kuralların Yorumlanması (Hangi kural neden `+2` veya `-3` aldı?).
5. **Slayt 5 (75 sn):** Deney Sonuçları ve Grafikler (`results/comparison_charts.png` — 4 yöntemin karşılaştırması ve %25–%79 düğüm azalması).
6. **Slayt 6 (30 sn):** Sonuç, Aktarılabilirlik (farklı harita boyutlarında başarı) ve Teşekkür.

## 5. Literatür Taraması İçin Başlangıç Kaynakları
1. Russell, S., & Norvig, P. *Artificial Intelligence: A Modern Approach* (AIMA), 4th Ed. — Chapters 3, 4, 7.
2. Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). *A Formal Basis for the Heuristic Determination of Minimum Cost Paths*. IEEE Transactions on Systems Science and Cybernetics.
3. Goldberg, D. E. (1989). *Genetic Algorithms in Search, Optimization, and Machine Learning*.
4. Poli, R., Langdon, W. B., & McPhee, N. F. (2008). *A Field Guide to Genetic Programming* (Evolutionary search heuristics).
5. Sturtevant, N. R. (2012). *Benchmarks for Grid-Based Pathfinding*. IEEE Transactions on Computational Intelligence and AI in Games.
