# EFC413 Dönem Projesi Final Raporu ve 5 Dakikalık Sunum Planı
**Grup 21 — Project 10: Evolutionary Knowledge-Guided Search**

---

## 1. Proje Özeti ve Problem Tanımı
Klasik **A\* (A-Star)** arama algoritması, tutarlı (monoton) ve kabul edilebilir (*admissible*) bir sezgisel fonksiyon ($h(n)$) kullandığında en kısa yolu (optimal çözümü) matematiksel olarak garanti eder. Ancak 2D ızgara (grid) tabanlı navigasyon problemlerinde çok sayıda alternatif yol aynı $f(n) = g(n) + h(n)$ toplam maliyetine sahip olur. Standart A\* bu eşit maliyetli düğümler arasında yönlendirici bir alan bilgisi (*domain knowledge*) kullanmadığında, özellikle $f(n) = C^*$ (optimal çözüm maliyeti) platosundaki yüzlerce düğümü gereksiz yere genişletir.

Bu projede klasik A\* algoritması, **Genetik Algoritma (GA)** ile evrimleştirilen **yorumlanabilir sembolik mantıksal kurallarla** güçlendirilmiştir. Sembolik kurallar $f(n)$ değerini değiştirmek yerine yalnızca **eşitlik bozma (tie-breaking)** aşamasında ikincil öncelik anahtarı olarak kullanılmıştır. Bu sayede:
1. **Optimalite %100 korunmuş** (tüm eğitim ve görülmemiş test haritalarında Standart A\* ile birebir aynı en kısa yol uzunluğu elde edilmiştir).
2. **Genişletilen düğüm sayısı** eğitim haritalarında ortalama **%66,26**, görülmemiş farklı boyut ve yoğunluktaki test haritalarında ise senaryoya göre **%24,60 ile %78,71** arasında azaltılmıştır.
3. Kara kutu (*black-box*) modellerin aksine, öğrenilen strateji `[-3, +3]` aralığındaki tam sayı ağırlıklar üzerinden doğrudan insan tarafından okunabilir ve yorumlanabilir kalmıştır.

---

## 2. Yöntem ve Sistem Mimarisi

### 2.1. Problem Ortamı: 2D Grid Labirent (`src/grid_env.py`)
- Haritalar `width x height` boyutlarında, `0` (boş hücre) ve `1` (duvar/engel) değerlerinden oluşan 2 boyutlu ızgaralardır.
- Başlangıç noktası sol üst köşe $S = (0, 0)$, hedef noktası sağ alt köşe $G = (H-1, W-1)$ olarak tanımlanmıştır.
- Ajan dört ana yönde (`UP`, `DOWN`, `LEFT`, `RIGHT`) birim maliyetle ($c = 1$) hareket eder.
- Harita üretici (`_generate_solvable_grid`), verilen `seed` ve engel olasılığı (`obstacle_prob`) ile rastgele ızgara üretir ve genişlik öncelikli arama (BFS, `_is_solvable`) ile başlangıçtan hedefe geçerli bir yol bulunduğunu doğrulayana kadar üretimi tekrarlar.

### 2.2. Kural Destekli Optimal A\* Araması (`src/astar.py`)
- Sezgisel fonksiyon olarak 4-komşuluklu ızgarada hem *kabul edilebilir* hem de *tutarlı* olan **Manhattan mesafesi** kullanılmıştır:
  $$h(n) = |r_n - r_G| + |c_n - c_G|$$
- Öncelik kuyruğuna (`heapq` min-heap) her komşu düğüm şu 4'lü demet (*tuple*) yapısıyla eklenir:
  $$\text{key}(n) = \big(f(n),\ \text{tie}(n),\ g(n),\ n\big)$$
- Burada birincil anahtar her zaman $f(n) = g(n) + h(n)$ değeridir. Sembolik kural değerlendiricisi (`rule_evaluator`) yalnızca ikincil anahtar olan $\text{tie}(n) = -\text{score}(n)$ değerini üretir (min-heap yapısında daha küçük $\text{tie}$ değeri daha önce çekilir).
- **Optimalite Garantisi:** Tutarlı $h(n)$ altında kuyruğun birincil sıralama ölçütü $f(n)$ olduğu için $f(n) > C^*$ olan hiçbir düğüm, $f(G) = C^*$ olan hedef düğümden önce genişletilemez. Dolayısıyla kural ağırlıkları ne olursa olsun bulunan yol her zaman en kısa yoldur.
- **Standart A\* Temel Çizgisi:** `rule_evaluator=None` verildiğinde $\text{tie}(n) = 0.0$ sabit kalır ve Python demet sıralaması eşit $f(n)$ değerlerinde üçüncü eleman olan $g(n)$ değerini **küçükten büyüğe** sıralar ($g$ küçük $\Leftrightarrow h = f - g$ büyük). Hedef düğüm $f = C^*$ konturunda en büyük $g(G) = C^*$ değerine sahip tek düğüm olduğundan, Standart A\* eşit maliyetli platodaki tüm erişilebilir düğümleri genişlettikten sonra hedefe ulaşır.

### 2.3. Sembolik Bilgi Tabanı ve 6 Kuralın Kod Mantığı (`src/rules.py`)
Her kromozom (`RuleSet`), aşağıdaki 6 sembolik kurala karşılık gelen 6 adet tam sayı ağırlıktan ($w_i \in \{-3, -2, -1, 0, +1, +2, +3\}$) oluşur. Pozitif ağırlık ilgili durumu ödüllendirir (öncelik verir), negatif ağırlık cezalandırır, `0` ise kuralı devre dışı bırakır:

$$\text{score}(\text{current}, \text{nxt}) = \sum_{i=1}^{6} w_i \cdot \phi_i(\text{maze}, \text{current}, \text{nxt}), \qquad \text{tie} = -\text{score}$$

| Gen Sırası | Kural Adı | Kod Fonksiyonu (`src/rules.py`) | Matematiksel / Mantıksal Koşul ($\phi_i$) | Çıktı Aralığı |
| :---: | :--- | :--- | :--- | :---: |
| 1 | `hedef_yonu` | `_moves_toward_goal` | `manhattan(nxt, goal) < manhattan(current, goal)` ise `1.0`, değilse `0.0`. Aday komşu hedefe Manhattan mesafesini azaltıyorsa tetiklenir. | $\{0, 1\}$ |
| 2 | `ana_eksen` | `_follows_main_axis` | Hedefe yaklaşırken (`_moves_toward_goal == 1`), satır farkı $\Delta r = |r_G - r_{\text{cur}}|$ ve sütun farkı $\Delta c = |c_G - c_{\text{cur}}|$ içinde hangisi daha büyükse (veya eşitse) o eksende adım atılıyorsa `1.0`, değilse `0.0`. | $\{0, 1\}$ |
| 3 | `cikmaz_sokak` | `_enters_dead_end` | `nxt != maze.goal and len(maze.get_neighbors(nxt)) <= 1` ise `1.0`. `nxt` hücresine `current`'tan gelindiği için boş komşu sayısının $\le 1$ olması, geri dönüş dışında hiçbir çıkış olmadığını (kesin çıkmaz sokağı) gösterir. | $\{0, 1\}$ |
| 4 | `acik_alan` | `_enters_open_area` | `len(maze.get_neighbors(nxt)) >= 3` ise `1.0`. Gidilen hücrenin en az 3 yönü açıksa (manevra kabiliyeti yüksek kavşak/açık alan) tetiklenir. | $\{0, 1\}$ |
| 5 | `hedef_yonu_kapali` | `_goal_side_blocked` | `nxt != goal` iken `nxt` hücresinin **tüm** boş komşuları hedefe `nxt`'ten daha uzaksa (`all(manhattan(n, goal) > manhattan(nxt, goal))`) `1.0`. İleriye doğru 1 adımlık bakışla (*1-step lookahead*) hedef tarafının duvarla tamamen kapandığını tespit eder. | $\{0, 1\}$ |
| 6 | `hedefe_yakinlik` | `_closeness_to_goal` | `-float(manhattan(nxt, maze.goal))` değerini döndürür. Diğer 5 ikili kuraldan farklı olarak mesafe ölçeğinde çalışır; pozitif ağırlık verildiğinde eşit $f$ konturunda hedefe daha yakın ($h$ küçük, $g$ büyük) düğümleri öne çeker. | $[-(W+H-2), 0]$ |

### 2.4. Genetik Algoritma (GA) Tasarımı ve Eğitim Süreci (`src/genetic.py`)
`results/evolved_rules.json` ve `src/genetic.py` içerisindeki doğrulanmış GA hiperparametreleri:
- **Eğitim Kümesi:** Toplam **36 harita** — tamamı `20x20` boyutunda; `%20`, `%25` ve `%30` engel yoğunluklarının her birinden 12'şer harita (`seed = 1000..1011`). Görülmemiş test haritalarıyla veri sızıntısını (*data leakage*) önlemek için test aşamasında yalnızca `seed < 1000` (`0..49`) kullanılmıştır.
- **GA Hiperparametreleri (`GAConfig`):**
  - Popülasyon Büyüklüğü (`population_size`): **30**
  - Nesil Sayısı (`generations`): **25**
  - Seçilim (`tournament_size`): **Turnuva seçilimi (boyut = 3)**
  - Çaprazlama (`crossover_rate`): **0.90** oranında **düzgün (uniform) çaprazlama** (her gen eşit olasılıkla iki ebeveynden birinden alınır)
  - Mutasyon (`mutation_rate`): **0.15** (her gen %15 olasılıkla `[-3, +3]` aralığında rastgele yeni bir tam sayı alır)
  - Elitizm (`elite_count`): En iyi **2** birey bir sonraki nesle doğrudan aktarılır
  - Rastgelelik Tohumu (`seed`): **42** (tam tekrarlanabilirlik)
- **Fitness Fonksiyonu:** Küçük değer daha iyidir (`1.0` = Standart A\* performansı):
  $$\text{Fitness}(R) = \frac{1}{36}\sum_{i=1}^{36}\left(\frac{E_R(M_i)}{E_{\text{std}}(M_i)} + 5.0 \cdot \frac{L_R(M_i) - L_{\text{std}}(M_i)}{L_{\text{std}}(M_i)}\right)$$
  Burada $E$ genişletilen düğüm sayısını, $L$ bulunan yol uzunluğunu, `PATH_PENALTY = 5.0` ise en kısa yoldan sapma cezasını temsil eder. Tie-breaking mimarisi sayesinde tüm bireylerde $L_R(M_i) = L_{\text{std}}(M_i)$ sağlanmış ve ikinci terim `0` kalmıştır.
- **Yakınsama Özeti:** 1. nesilde popülasyonun ortalama fitness değeri **`0.7149`**, en iyi bireyin fitness değeri **`0.3507`** iken; GA **11. nesilde `0.3438` (`0.343815`) en iyi fitness değerine yakınsamış** ve 25. nesil sonunda popülasyon ortalaması da **`0.3510`** düzeyine inmiştir (harita bazında normalize düğüm oranında ortalama **%65,62** tasarruf).

---

## 3. Evrimleşen Kuralların Yorumlanabilirliği

GA'nın hiçbir insan müdahalesi olmadan keşfettiği en iyi kromozom (`(1, 2, -3, 1, -3, 2)`) ile uzman sezgisiyle yazılan El ile Kurallı (`(2, 1, -2, 1, -2, 1)`) ağırlıkların karşılaştırması:

| Kural Adı | El ile Kurallı Ağırlık | Evrimsel (GA) Ağırlık | GA'nın Öğrendiği Sembolik Stratejinin Yorumu |
| :--- | :---: | :---: | :--- |
| `cikmaz_sokak` | `-2` | **`-3`** | **Maksimum Ceza:** Çıkmaz sokağa girmek hedefe ulaşma şansı olmayan gereksiz bir genişletmedir; GA izin verilen en sert cezayı (`-3`) vermiştir. |
| `hedef_yonu_kapali` | `-2` | **`-3`** | **Maksimum Ceza (1-Adım İleri Bakış):** Hücre boş görünse bile hedefe bakan komşularının tamamı duvarla kapalıysa bir sonraki adım $f$ maliyetini artırmak zorundadır; GA bu "gizli tuzak" hücrelerden güçlü biçimde kaçınmayı öğrenmiştir. |
| `hedefe_yakinlik` | `+1` | **`+2`** | **Güçlü Derinlik Önceliği:** Eşit $f = g + h$ konturunda $h$ değeri en küçük (hedefe en yakın) öncü düğümü takip ederek aramayı BFS benzeri yayılmadan kurtarıp hedefe odaklar. |
| `ana_eksen` | `+1` | **`+2`** | **Dengeli Eksen İlerlemesi:** Hedefe uzak kalınan ana ekseni önceliklendirerek harita kenarlarına erken sıkışmayı önler, engeller etrafında esnek manevra alanı bırakır. |
| `hedef_yonu` | `+2` | **`+1`** | **Tekrarı Azaltılmış Ödül:** `hedefe_yakinlik` zaten $h$ azalışını ödüllendirdiği için GA bu kuralı `+1`'e çekerek ikili ödüllerin mesafe ölçeğini bozmasını engellemiştir. |
| `acik_alan` | `+1` | **`+1`** | **Yardımcı Eşitlik Bozucu:** Diğer tüm koşullar eşit olduğunda dar geçitler yerine en az 3 yönü açık kavşak hücrelerini tercih eder. |

**Nasıl Birlikte Çalışıyorlar?** Ajan $(r, c)$ konumundayken hem `DOWN` hem de `RIGHT` adımı hedefe yaklaşıyorsa, her iki komşunun $f$ maliyeti ve `hedefe_yakinlik` ($-h$) skoru **birebir aynıdır**. İşte bu noktada GA'nın yerel yapısal kuralları devreye girer: yönlerden biri kapalı bir cebe (`hedef_yonu_kapali = -3`) veya çıkmaz sokağa (`cikmaz_sokak = -3`) bakıyorsa anında elenir; ikisi de açıksa ana eksen (`+2`) ve açık alan (`+1`) kuralları en verimli koridoru seçer.

---

## 4. Doğrulanmış Deney Sonuçları

Tüm deneyler `src/run_experiments.py` ile çalıştırılmış ve sonuçlar `results/experiment_results.json` dosyasına kaydedilmiştir. Kontrol grubu olan **Rastgele Kurallı A\***, tek bir rastgele tohumun yaratabileceği varyansı ortadan kaldırmak için **10 bağımsız rastgele kural setinin (`seed=7` üreteciyle) ortalaması** olarak hesaplanmıştır.

### 4.1. Eğitim Haritaları Performansı (36 Harita: `20x20`, `%20/%25/%30` Engel, `seed 1000–1011`)

| Yöntem | Ort. Genişletilen Düğüm | Standart A\*'a Göre İyileşme | Ort. Çalışma Süresi (ms) | Ort. Yol Uzunluğu (Optimalite) |
| :--- | :---: | :---: | :---: | :---: |
| **Standart A\*** | 198,50 | %0,00 | 0,722 | **38,72** |
| **Rastgele Kurallı A\*** *(10 Set Ort.)* | 159,58 | +%19,61 | 2,104 | **38,72** |
| **El ile Kurallı A\*** | 67,03 | +%66,23 | 0,974 | **38,72** |
| **Evrimsel (GA) Kurallı A\*** | **66,97** | **+%66,26** | 1,292 | **38,72** |

### 4.2. Görülmemiş (Unfamiliar) Test Haritaları Performansı (4 Senaryo x 50 Harita = 200 Harita, `seed 0–49`)
GA yalnızca `20x20` boyutundaki haritalarda eğitilmiş olmasına rağmen, eğitimde hiç görmediği `20x20`, `30x30` ve `40x40` boyutlarındaki ve `%35`'e varan engel yoğunluklarındaki 200 test haritasında değerlendirilmiştir:

| Test Senaryosu (50'şer Harita) | Yöntem | Ort. Genişletilen Düğüm | Standart A\*'a Göre İyileşme | Ort. Çalışma Süresi (ms) | Ort. Yol Uzunluğu (Optimalite) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **20x20 (%25 Engel)** | Standart A\* | 170,62 | %0,00 | 0,615 | **38,40** |
| | Rastgele Kurallı A\* *(10 Set Ort.)* | 135,98 | +%20,30 | 1,799 | **38,40** |
| | El ile Kurallı A\* | **52,54** | **+%69,21** | 1,058 | **38,40** |
| | Evrimsel (GA) Kurallı A\* | 54,08 | +%68,30 | 0,911 | **38,40** |
| **30x30 (%30 Engel)** | Standart A\* | 272,24 | %0,00 | 0,880 | **59,52** |
| | Rastgele Kurallı A\* *(10 Set Ort.)* | 230,99 | +%15,15 | 3,149 | **59,52** |
| | El ile Kurallı A\* | 136,06 | +%50,02 | 2,588 | **59,52** |
| | Evrimsel (GA) Kurallı A\* | **135,28** | **+%50,31** | 2,334 | **59,52** |
| **40x40 (%25 Engel)** | Standart A\* | 605,86 | %0,00 | 2,060 | **78,28** |
| | Rastgele Kurallı A\* *(10 Set Ort.)* | 463,57 | +%23,49 | 5,951 | **78,28** |
| | El ile Kurallı A\* | 133,10 | +%78,03 | 2,813 | **78,28** |
| | Evrimsel (GA) Kurallı A\* | **128,96** | **+%78,71** | 2,450 | **78,28** |
| **40x40 (%35 Engel)** | Standart A\* | 443,90 | %0,00 | 1,295 | **86,44** |
| | Rastgele Kurallı A\* *(10 Set Ort.)* | 411,99 | +%7,19 | 5,187 | **86,44** |
| | El ile Kurallı A\* | **333,34** | **+%24,91** | 5,009 | **86,44** |
| | Evrimsel (GA) Kurallı A\* | 334,68 | +%24,60 | 5,111 | **86,44** |

> **Optimalite Doğrulaması:** Toplam **236 haritanın tamamında** (36 eğitim + 200 görülmemiş test haritası) 4 yöntemin hepsi (ve 10 rastgele kural setinin tamamı) tek bir adımda bile sapma göstermeden **%100 aynı en kısa yol uzunluğunu** bulmuştur (`src/run_experiments.py` içinde `assert` ile doğrulanmıştır).

### 4.3. Görsel Bulgular
1. **Genel Karşılaştırma ve Yakınsama (`results/comparison_charts.png`):** Sol panelde 4 görülmemiş test grubunda Evrimsel (GA) ve El ile Kurallı yöntemlerin Standart A\* ve Rastgele Kurallı kontrol grubuna kıyasla sağladığı belirgin düğüm tasarrufu; sağ panelde ise GA'nın 11. nesilde `0.3438` fitness değerine kararlı yakınsaması görülmektedir.
2. **Örnek Labirent Üzerinde Arama Uzayı (`results/maze_comparison.png`):** Görülmemiş `30x30 (%30 Engel, seed=3)` test haritasında Standart A\* optimal yolu (`58` adım) bulmak için haritanın büyük bölümünü tarayarak **398 düğüm** genişletirken, Evrimsel (GA) Kurallı A\* çıkmaz ve önü kapalı koridorları daha girmeden eleyerek yalnızca **67 düğüm** (**-%83,17 azalma**) ile aynı `58` adımlık en kısa yolu bulmuştur.

---

## 5. Tartışma ve Teknik Analiz

### 5.1. Yüksek Engel Yoğunluğunda (`%35`) Kazanımın Neden Daraldığı (`%78,71` $\rightarrow$ `%24,60`)
Dechter ve Pearl'ün (1985) klasik optimalite teoremine göre, tutarlı bir sezgisel kullanan herhangi bir optimal A\* algoritması $f(n) < C^*$ koşulunu sağlayan **tüm** erişilebilir düğümleri zorunlu olarak genişletir; eşitlik bozma (tie-breaking) kuralları yalnızca **son katman olan $f(n) = C^*$ platosundaki** düğüm genişletmelerini azaltabilir.
- **`40x40 (%25 Engel)` senaryosunda:** Başlangıç ile hedef arasındaki teorik Manhattan alt sınırı $h(S) = 39 + 39 = 78$ iken gerçekleşen ortalama en kısa yol **`78,28`** adımdır. Haritaların büyük çoğunluğunda $C^* = 78$ olduğu için $f(n) < C^*$ kümesi neredeyse boştur ve arama uzayının tamamı geniş bir $f(n) = 78$ platosundan oluşur. Standart A\* bu platoda `605,86` düğüm genişletirken, Evrimsel A\* platoyu doğrudan hedef yönünde keserek `128,96` düğümde (`+%78,71` iyileşme) sonuca ulaşır.
- **`40x40 (%35 Engel)` senaryosunda:** 2D kare ızgarada sızma (*percolation*) eşiğine yaklaşıldığı için büyük duvar blokları doğrudan geçişi kapatır ve ortalama en kısa yol **`86,44`** adıma yükselir ($C^* - h(S) \approx +8,44$ adım dolambaç). Bu durum $78 \le f(n) < C^*$ aralığında yüzlerce düğümlük bir **"zorunlu genişletme bölgesi"** (duvar arkası cepler ve geri dönüşler) oluşturur. Optimaliteyi koruyan hiçbir tie-breaking yöntemi $f(n) < C^*$ düğümlerini atlayamayacağı için teorik tasarruf üst sınırı daralır ve iyileşme `%24,60` (`443,90` $\rightarrow$ `334,68`) düzeyinde gerçekleşir. Ek olarak dar koridorlarda eşit maliyetli alternatif komşu sayısının azalması da kuralların seçim serbestliğini kısıtlar.

### 5.2. El ile Kurallı A\* vs. Evrimsel (GA) Kurallı A\*
- Küçük (`20x20 %25`) veya çok sıkışık (`40x40 %35`) haritalarda iki yöntem neredeyse başa baş sonuç üretirken (`52,54` vs `54,08`; `333,34` vs `334,68`), arama uzayının ve eşit-$f$ platosunun büyüdüğü **`30x30 (%30)`** ve özellikle **`40x40 (%25)`** senaryolarında GA, yalnızca `20x20` haritalarda eğitilmiş olmasına rağmen uzman tasarımını geride bırakmıştır (`128,96` vs `133,10`).
- Teknik olarak El ile Kurallı ağırlıklarda `hedefe_yakinlik = +1` seçildiği için, ikili kuralların toplam ağırlığı (`hedef_yonu +2`, `ana_eksen +1`, `acik_alan +1` = `+4`) zaman zaman $h$ değeri daha büyük (hedeften daha uzak) bir eşit-$f$ düğümünün daha yakın bir düğümün önüne geçmesine yol açabilmektedir. GA ise `hedefe_yakinlik = +2` ile `cikmaz_sokak = -3` ve `hedef_yonu_kapali = -3` arasındaki dengeyi hassas biçimde optimize ederek yalnızca gerçek bir engel/çıkmaz tespit edildiğinde (`-3`) yan dala sapma davranışını otomatik öğrenmiştir. Ayrıca uzman kuralları insan mühendisliği gerektirirken GA bu bilgiyi doğrudan deneyimle çıkarmıştır.

### 5.3. Genişletilen Düğüm Sayısı ve Çalışma Süresi (Runtime) Dengesi
- Standart A\* her komşu düğüm için yalnızca sabit zamanlı $O(1)$ aritmetik Manhattan farkı hesaplarken, kurallı A\* yöntemleri her komşu eklemesinde 6 sembolik kuralı çalıştırmakta; özellikle `cikmaz_sokak`, `acik_alan` ve `hedef_yonu_kapali` kuralları `maze.get_neighbors(nxt)` çağrısıyla 1 adım ilerideki komşulukları sorgulamaktadır.
- Bu düğüm-başına kural değerlendirme ek yükü (*per-edge Python overhead*) nedeniyle, düğüm kazancının `%24,60` olduğu `40x40 (%35)` senaryosunda çalışma süresi `1,295 ms`'den `5,111 ms`'ye çıkmaktadır.
- Buna karşılık düğüm kazancının **`%78,71`** olduğu **`40x40 (%25)`** senaryosunda, genişletilen düğüm ve öncelik kuyruğu (`heapq`) işlemlerindeki **4,7 katlık azalma** (`605,86` $\rightarrow$ `128,96`), Python düzeyindeki kural hesaplama maliyetini büyük ölçüde amorti etmiş ve Evrimsel A\* (`2,450 ms`), hem El ile Kurallı A\*'tan (`2,813 ms`) hem de Rastgele Kurallı A\*'tan (`5,951 ms`) daha hızlı çalışarak Standart A\*'a (`2,060 ms`) çok yaklaşmıştır.
- Fiziksel robotik simülasyonu, 3B çarpışma kontrolü veya karmaşık oyun durum değerlendirmesi gibi bir düğümü genişletmenin milisaniyeler sürdüğü gerçek dünya problemlerinde, düğüm genişletme sayısındaki `%50–%79` oranındaki azalma doğrudan birkaç kat toplam hızlanma sağlayacaktır.

---

## 6. Literatür Taraması

Aşağıda projemizin kuramsal temelini oluşturan klasik A\*, eşitlik bozma (*tie-breaking*), ızgara tabanlı yol bulma kıyaslamaları ve evrimsel sezgisel arama alanlarındaki **8 temel akademik kaynak** ve özetleri sunulmuştur:

1. **Hart, P. E., Nilsson, N. J., & Raphael, B. (1968).** *A Formal Basis for the Heuristic Determination of Minimum Cost Paths*. *IEEE Transactions on Systems Science and Cybernetics*, 4(2), 100–107.  
   A\* algoritmasını $f(n) = g(n) + h(n)$ değerlendirme fonksiyonuyla literatüre kazandıran kurucu makaledir. Yazarlar sezgisel fonksiyonun gerçek kalan maliyeti aşmaması (*admissibility*) durumunda A\*'ın her zaman optimal (en düşük maliyetli) yolu bulacağını ve tutarlılık (*consistency*) varsayımı altında düğümlerin yeniden açılmasına gerek kalmadığını matematiksel olarak kanıtlamıştır. Projemizdeki `src/astar.py` modülü bu çalışmadaki tutarlı Manhattan sezgiseli ve kapalı küme (*closed set*) mimarisi üzerine inşa edilmiştir.

2. **Dechter, R., & Pearl, J. (1985).** *Generalized Best-First Search Strategies and the Optimality of A\**. *Journal of the ACM (JACM)*, 32(3), 505–536.  
   En-iyi-öncelikli (*best-first*) arama algoritmalarını genel bir kuramsal çerçevede inceleyerek A\*'ın hangi koşullarda "optimal verimli" (*optimally efficient*) olduğunu resmileştirmiştir. Makale, tutarlı bir sezgisel kullanıldığında tüm optimal algoritmaların $f(n) < C^*$ koşulundaki düğümleri zorunlu olarak genişletmesi gerektiğini, algoritmalar arasındaki düğüm farkının ise yalnızca $f(n) = C^*$ sınır konturundaki eşitlik bozma tercihlerinden kaynaklandığını ispatlamaktadır. Bu teorem, projemizde `%25` engel yoğunluğunda `%78,71` olan düğüm tasarrufunun `%35` engel yoğunluğunda ($C^* > h(S)$ arttığında) neden `%24,60`'a daraldığını doğrudan açıklamaktadır.

3. **Goldberg, D. E. (1989).** *Genetic Algorithms in Search, Optimization, and Machine Learning*. Addison-Wesley.  
   Genetik Algoritmaların kromozom temsili, seçilim baskısı, çaprazlama, mutasyon ve şema teoremi (*schema theorem*) temellerini sistematikleştiren klasik başvuru eseridir. Kitapta ayrık veya tam sayı parametre uzaylarında popülasyon tabanlı evrimsel aramanın yerel optimumlardan kaçınarak yüksek kaliteli çözümlere nasıl yakınsadığı gösterilmektedir. Projemizdeki `src/genetic.py` modülünde kullanılan turnuva seçilimi, elitizm, düzgün çaprazlama ve gen bazlı mutasyon operatörleri Goldberg'in standart GA tasarım ilkelerini izlemektedir.

4. **Poli, R., Langdon, W. B., & McPhee, N. F. (2008).** *A Field Guide to Genetic Programming*. Lulu Enterprises / GP Books.  
   Evrimsel hesaplama ile sembolik kural ve program yapılarının otomatik sentezlenmesini ele alan kapsamlı bir rehberdir. Eserde özellikle evrimsel hiper-sezgiseller (*evolutionary hyper-heuristics*) bölümü altında, insan tarafından tanımlanan temel alan özniteliklerinin evrimsel algoritmalarla birleştirilerek yorumlanabilir karar kuralları üretilmesi incelenmektedir. Projemizde 6 sembolik çevre kuralının doğrusal kombinasyon ağırlıklarının GA ile öğrenilmesi, bu yaklaşımla hem yüksek genelleme hem de insan tarafından okunabilir kural çıkarımı sağlamaktadır.

5. **Sturtevant, N. R. (2012).** *Benchmarks for Grid-Based Pathfinding*. *IEEE Transactions on Computational Intelligence and AI in Games*, 4(2), 144–148.  
   2D ızgara tabanlı yol bulma algoritmalarının adil ve tekrarlanabilir biçimde karşılaştırılması için standart harita kümeleri, engel topolojileri ve performans metriklerini (genişletilen düğüm sayısı, çalışma süresi, çözüm optimalitesi) tanımlayan çalışmadır. Makale, farklı harita boyutları ve engel yoğunluklarında yapılan değerlendirmelerin yanı sıra öncelik kuyruğundaki deterministik eşitlik bozma (*tie-breaking*) düzeninin deney sonuçları üzerinde belirleyici etkisi olduğunu vurgulamaktadır. Deney kurgumuzdaki çoklu boyut (`20x20`, `30x30`, `40x40`), değişen engel oranları (`%25–%35`) ve ayrı eğitim/test tohumları bu kıyaslama metodolojisine uygun tasarlanmıştır.

6. **Elyasaf, A., Hauptman, A., & Sipper, M. (2012).** *Evolutionary Design of FreeCell Solvers*. *IEEE Transactions on Computational Intelligence and AI in Games*, 4(4), 270–281.  
   Alan-özel sembolik durum özniteliklerinin ağırlıklarını Genetik Algoritma tabanlı bir hiper-sezgisel çerçeveyle evrimleştirerek tek-ajanlı sezgisel arama algoritmalarını yönlendiren öncü çalışmalardandır. Yazarlar, el ile ayarlanan sezgiseller yerine evrimleştirilmiş ağırlık kombinasyonları kullanıldığında arama uzayında genişletilen düğüm sayısının %78'in üzerinde azaldığını deneysel olarak göstermiştir. Projemiz olan *Evolutionary Knowledge-Guided Search*, aynı "sembolik öznitelik + GA ile ağırlık evrimi + sezgisel arama yönlendirmesi" paradigmasını 2D engelli navigasyon problemine optimalite garantisiyle uyarlamaktadır.

7. **Asai, M., & Fukunaga, A. (2016).** *Tiebreaking Strategies for A\* Search: How to Explore the Final Frontier*. *Proceedings of the Thirtieth AAAI Conference on Artificial Intelligence (AAAI-2016)*, pp. 673–679.  
   A\* aramasında eşit $f(n)$ değerine sahip düğümler arasındaki eşitlik bozma (*tie-breaking*) stratejisinin önemsiz bir uygulama detayı olmadığını, aksine son $f = C^*$ platosundaki düğüm patlamasını belirleyen kritik faktör olduğunu kanıtlayan çalışmadır. Yazarlar $f = C^*$ platosu içindeki aramayı optimalite kısıtı altında çalışan ikincil bir yönlendirilmiş arama olarak modellemiş ve çoklu-sezgisel eşitlik bozucuların arama performansını dramatik biçimde artırdığını göstermiştir. Projemizde $(f, \text{tie}, g, n)$ kuyruk mimarisiyle sembolik kuralların yalnızca $\text{tie}$ bileşenine uygulanması, Asai ve Fukunaga'nın tanımladığı bu güvenli ikincil yönlendirme ilkesinin evrimsel bir uygulamasıdır.

8. **Russell, S., & Norvig, P. (2020).** *Artificial Intelligence: A Modern Approach (AIMA)*, 4th Edition. Pearson — Chapters 3, 4, 7.  
   Dersimizin de ana kaynağı olan bu eserde 3. bölüm bilgili arama stratejilerini (A\*, kabul edilebilirlik, tutarlılık ve $f$-konturları), 4. bölüm yerel arama ve Genetik Algoritmaları, 7. bölüm ise mantıksal/sembolik bilgi tabanlı ajanları ele almaktadır. Projemiz bu üç bölümü tek bir hibrit mimaride birleştirerek sembolik alan bilgisini (Bölüm 7), evrimsel optimizasyonla (Bölüm 4) öğrenip optimal A\* aramasına (Bölüm 3) entegre etmektedir.

---

## 7. 5 Dakikalık Sunum Planı (7 Slayt — Toplam 300 Saniye)

> **Grup Sunum Paylaşımı Önerisi:**  
> - **Üye 1 (Slayt 1–2 | 75 sn):** Problem tanımı ve optimaliteyi koruyan A\* + Tie-Breaking mimarisi  
> - **Üye 2 (Slayt 3–4 | 90 sn):** 6 sembolik kural, GA eğitim döngüsü ve evrimleşen kuralların yorumu  
> - **Üye 3 (Slayt 5–6 | 95 sn):** Örnek labirent görseli ve 200 görülmemiş haritadaki deney sonuçları  
> - **Üye 4 (Slayt 7 | 40 sn):** Teknik çıkarımlar, literatür bağlantısı ve kapanış

---

### Slayt 1 — Başlık ve Problem Tanımı (35 Saniye)
- **Ekranda Yer Alacak Kısa Maddeler:**
  - **EFC413 Dönem Projesi — Grup 21:** *Project 10: Evolutionary Knowledge-Guided Search*
  - **Problem:** Standart A\* en kısa yolu garanti eder ancak eşit $f(n) = g(n) + h(n)$ maliyetli platolarda çok fazla gereksiz düğüm genişletir.
  - **Araştırma Sorusu:** A\*'ın en kısa yol garantisini (optimalitesini) hiç bozmadan, Genetik Algoritma ile öğrenilen **yorumlanabilir sembolik kurallarla** arama uzayını daraltabilir miyiz?
- **Görsel Referansı:** `results/maze_comparison.png` görselinin sol panelinden küçük bir önizleme (Standart A\*'ın mavi genişletme bulutu).
- **Konuşmacı Notları (Speaker Notes):**
  > "Merhaba hocam ve arkadaşlar, biz Grup 21 olarak Project 10 — Evrimsel Bilgi Destekli Arama projesini gerçekleştirdik. Bildiğiniz gibi A\* algoritması Manhattan mesafesiyle en kısa yolu garanti eder; ancak 2 boyutlu engelli haritalarda yüzlerce hücre aynı $f = g + h$ maliyetini paylaşır. Standart A\* bu eşitlik durumlarında körlemesine yayıldığı için çok fazla düğüm genişletir. Bizim hedefimiz, A\*'ın optimalitesinden taviz vermeden, Genetik Algoritma ile evrimleştirilen insan tarafından okunabilir sembolik kurallarla aramayı hızlandırmaktı."

---

### Slayt 2 — Çözüm Mimarisi: Optimaliteyi Koruyan Kural Destekli A\* (40 Saniye)
- **Ekranda Yer Alacak Kısa Maddeler:**
  - **2D Grid Ortamı (`grid_env.py`):** 4 yönlü hareket, birim maliyet, BFS ile çözülebilirliği doğrulanmış haritalar.
  - **Öncelik Kuyruğu Anahtarı (`astar.py`):** `(f_score, tie_breaker, g_score, konum)`
  - **Optimalite Garantisi:** Kurallar $f(n) = g(n) + h(n)$ değerine **dokunmaz**, yalnızca eşit $f$ değerleri arasında `tie_breaker` üretir.
  - **4 Karşılaştırma Grubu:** 1) Standart A\* · 2) El ile Kurallı · 3) Rastgele Kurallı *(10 set ort.)* · 4) Evrimsel (GA) Kurallı.
- **Görsel Referansı:** Kuyruk yapısını gösteren tek satırlık şema: `f(n) [Optimalite Kilidi]  -->  tie(n) = -KuralSkoru [Akıllı Yönlendirme]`.
- **Konuşmacı Notları (Speaker Notes):**
  > "Optimaliteyi korumak için kuralları sezgisel fonksiyona doğrudan eklemek yerine öncelik kuyruğunun ikinci bileşeni olan `tie_breaker` aşamasına yerleştirdik. Birincil anahtar her zaman $f = g + h$ kaldığı için algoritma en kısa yoldan matematiksel olarak sapamaz; yalnızca eşit maliyetli yollar arasında hangi yöne önce bakacağını kurallarla seçer. Deneylerimizde bu yaklaşımı Standart A\*, uzman tarafından yazılan El ile Kurallı A\*, 10 rastgele kural setinin ortalaması olan Rastgele Kurallı A\* ve Evrimsel A\* olmak üzere dört yöntemle kıyasladık."

---

### Slayt 3 — Sembolik Kurallar ve Genetik Algoritma Tasarımı (45 Saniye)
- **Ekranda Yer Alacak Kısa Maddeler:**
  - **Kromozom (`RuleSet`):** 6 sembolik kural için `[-3, +3]` aralığında 6 tam sayı gen (`+` ödül, `-` ceza, `0` pasif).
  - **6 Sembolik Kural:** `hedef_yonu`, `ana_eksen`, `cikmaz_sokak`, `acik_alan`, `hedef_yonu_kapali` *(1-adım ileri bakış)*, `hedefe_yakinlik`.
  - **GA Parametreleri (`genetic.py`):** Popülasyon = `30`, Nesil = `25`, Turnuva = `3`, Uniform Çaprazlama = `0.90`, Mutasyon = `0.15`, Elitizm = `2`, Seed = `42`.
  - **Eğitim & Yakınsama:** 36 harita (`20x20`, `%20–%30` engel, `seed 1000–1011`) üzerinde **11. nesilde `0.3438` fitness** değerine yakınsama.
- **Görsel Referansı:** `results/comparison_charts.png` sağ paneli (*GA Eğitim Süreci Yakınsama Eğrisi — 11. nesil yakınsama işaretli*).
- **Konuşmacı Notları (Speaker Notes):**
  > "Bilgi tabanımızda 6 sembolik kural tanımladık: hedefe yönelme, ana ekseni takip etme, çıkmaz sokak tespiti, açık alan tercihi, 1 adım ileride hedef yönünün duvarla kapalı olması ve hedefe yakınlık. Her birey bu 6 kuralın -3 ile +3 arasındaki tam sayı ağırlıklarından oluşan 6 genlik bir kromozomdur. 30 bireyli popülasyonu yalnızca 20x20 boyutundaki 36 eğitim haritasında evrimleştirdik. Sağdaki yakınsama grafiğinde görüldüğü gibi popülasyon ortalaması 0.71'den başlarken en iyi birey 11. nesilde 0.3438 normalize düğüm oranına yakınsadı."

---

### Slayt 4 — Evrimleşen Kuralların Yorumlanabilirliği (45 Saniye)
- **Ekranda Yer Alacak Kısa Maddeler:**
  - **Tuzaklardan Maksimum Kaçınma:** `cikmaz_sokak = -3` ve `hedef_yonu_kapali = -3` (1 adım ilerisi kapalı ceplere hiç girme).
  - **Hedefe Odaklı İlerleme:** `hedefe_yakinlik = +2` ve `ana_eksen = +2` (eşit $f$ platosunda en derin ve dengeli rotayı izle).
  - **Yardımcı Kurallar:** `hedef_yonu = +1`, `acik_alan = +1`.
  - **İnsan vs. GA Farkı:** El ile kurallarda `hedefe_yakinlik = +1` iken GA bunu `+2` ve cezaları `-3` yaparak gereksiz geri sıçramaları önlemiştir.
- **Görsel Referansı:** 6 kuralın `El ile Kurallı` vs `Evrimsel (GA)` ağırlıklarını gösteren renkli karşılaştırma tablosu (Bölüm 3 tablosu).
- **Konuşmacı Notları (Speaker Notes):**
  > "Kara kutu modellerden farklı olarak GA'nın öğrendiği ağırlıkları doğrudan okuyabiliyoruz. GA çıkmaz sokaklara ve hedef yönü duvarla kapalı hücrelere izin verilen en sert ceza olan -3'ü verdi. Hedefe yakınlık ve ana eksen kurallarına +2, hedef yönü ve açık alana ise +1 atadı. İlginç bir bulgu olarak, bizim elle yazdığımız kurallarda hedefe yakınlık +1 ve cezalar -2 idi; GA bu ağırlıkları +2 ve -3'e yükselterek yalnızca gerçek bir engel veya çıkmaz sokak gördüğünde yan dala sapma dengesini kendiliğinden keşfetti."

---

### Slayt 5 — Görsel Vaka Analizi: Görülmemiş Labirentte A\* vs. Evrimsel A\* (45 Saniye)
- **Ekranda Yer Alacak Kısa Maddeler:**
  - **Görülmemiş Test Haritası:** `30x30`, `%30 Engel`, `seed = 3` (eğitim boyutundan `2,25x` daha geniş alan).
  - **Standart A\* (Sol):** **398 genişletilen düğüm** · Yol uzunluğu: **58** (Optimal).
  - **Evrimsel (GA) A\* (Sağ):** **67 genişletilen düğüm (-%83,2 azalma!)** · Yol uzunluğu: **58** (Optimal).
  - Mavi bölgeler genişletilen düğümleri, yeşil çizgi ise her iki algoritmanın bulduğu aynı en kısa yolu gösterir.
- **Görsel Referansı:** `results/maze_comparison.png` (tam ekran yan yana labirent karşılaştırması).
- **Konuşmacı Notları (Speaker Notes):**
  > "Bu farkın harita üzerinde ne anlama geldiğini eğitimde hiç görülmemiş 30x30 boyutunda ve %30 engelli bir test haritasında yan yana görüyoruz. Solda Standart A\*, 58 adımlık en kısa yolu bulana kadar maviyle gösterilen 398 düğümü genişleterek haritanın neredeyse tamamına yayılıyor. Sağda ise yalnızca 20x20 haritalarda eğitilen Evrimsel A\*, kapalı cepleri 1 adım önceden sezerek sadece 67 düğüm genişletiyor; yani düğüm sayısını %83,2 azaltarak birebir aynı 58 adımlık en kısa yolu buluyor."

---

### Slayt 6 — Nicel Deney Sonuçları ve Ölçeklenebilirlik (50 Saniye)
- **Ekranda Yer Alacak Kısa Maddeler:**
  - **200 Görülmemiş Test Haritası (`seed 0–49`, her grupta 50 harita) — %100 Optimalite Korundu:**
    - `20x20 (%25)`: `170,6` $\rightarrow$ **`54,1` düğüm (-%68,3)** | El ile: `52,5` | Rastgele: `136,0`
    - `30x30 (%30)`: `272,2` $\rightarrow$ **`135,3` düğüm (-%50,3)** | El ile: `136,1` | Rastgele: `231,0`
    - `40x40 (%25)`: `605,9` $\rightarrow$ **`129,0` düğüm (-%78,7)**, Süre: `2,06 ms` vs `2,45 ms` (4x büyük haritada en yüksek kazanç!)
    - `40x40 (%35)`: `443,9` $\rightarrow$ **`334,7` düğüm (-%24,6)** (yüksek engelde zorunlu $f < C^*$ bölgesi kazancı sınırlar).
- **Görsel Referansı:** `results/comparison_charts.png` sol paneli (*4 Senaryoda 4 Yöntem Sütun Grafiği*) + Bölüm 4.2 özet tablosu.
- **Konuşmacı Notları (Speaker Notes):**
  > "200 görülmemiş test haritasının tamamında dört yöntemin hepsi %100 aynı optimal yol uzunluğunu korudu. Soldaki grafikte görüldüğü gibi 10 kural seti ortalamasıyla çalışan Rastgele Kurallı kontrol grubu yalnızca %7 ila %23 iyileşme sağlarken, Evrimsel A\* eğitim boyutunun dört katı olan 40x40 %25 haritalarda düğüm sayısını 605,9'dan 129,0'a düşürerek %78,7 iyileşme sağladı ve El ile Kurallı yöntemi de geride bıraktı. Üstelik 40x40 %25'te 4,7 kat daha az düğüm genişlettiği için kural hesaplama maliyetini büyük ölçüde amorti ederek 2,45 milisaniyede çalıştı. %35 engel yoğunluğunda kazanımın %24,6'ya inmesi ise Dechter ve Pearl teoremiyle uyumlu olarak büyük duvar dolambaçlarının zorunlu $f < C^*$ bölgesini büyütmesinden kaynaklanmaktadır."

---

### Slayt 7 — Genel Sonuçlar ve Çıkarımlar (40 Saniye)
- **Ekranda Yer Alacak Kısa Maddeler:**
  - **Optimal + Yorumlanabilir Hibrit Yapay Zekâ:** Sembolik kurallar (AIMA Böl. 7) + Genetik Algoritma (Böl. 4) + A\* Araması (Böl. 3).
  - **Güçlü Genelleme (Transferability):** Sadece `20x20` haritalarda öğrenilen 6 tam sayı ağırlık, `30x30` ve `40x40` görülmemiş haritalara doğrudan aktarıldı.
  - **Temel Katkı:** En kısa yol garantisinden sıfır ödün vererek `%24,6` – `%78,7` daha az düğüm genişletme ve insan tarafından okunabilir strateji keşfi.
  - *Dinlediğiniz için teşekkür ederiz — Sorularınızı yanıtlamaktan memnuniyet duyarız.*
- **Görsel Referansı:** Üçlü kesişim diyagramı / özet kutusu (`Optimalite: %100 Korundu | En İyi Azalma: %78,7 | Kurallar: 6 Yorumlanabilir Gen`).
- **Konuşmacı Notları (Speaker Notes):**
  > "Özetle projemizde A\* aramasını Genetik Algoritma ile evrimleştirilen 6 sembolik kuralla birleştirdik. Yalnızca küçük 20x20 haritalarda öğrendiğimiz kuralların 40x40 haritalara doğrudan genelleme yapabildiğini, optimaliteyi %100 korurken düğüm genişletmelerini %78,7'ye kadar azalttığını ve Rastgele kontrol grubuna kıyasla başarının gerçekten öğrenilen sembolik bilgiden geldiğini doğruladık. Dinlediğiniz için teşekkür ederiz, sorularınız varsa memnuniyetle yanıtlayabiliriz."
