# 38 Seconds Of — devam notu (22 Aralık 2026)

Bu not, önceki uzun sohbeti yeni bir sohbette aynen sürdürmek için yazıldı. Yeni sohbetteki Claude: önce bunu oku, sonra repo'daki CLAUDE.md'yi oku. Ömer kısa Türkçe yazar, sen de kısa Türkçe cevap ver. Karar onunsa (içerik, kanal yönü, para) soru kutusuyla sor; diğer her şeyde makul varsayılanı seç ve söyle.

## 1 Ocak 10:15 — "sen karar ver" ilk analiz
- Instagram: `sport-pick-swat` 11 saatte 31.524 izlenme (diğer spor videolarının ortancası 2.360), 408 beğeni, 8 yorum. `sport-pick-tip` 3.464.
- TikTok ortalama izlenme: swat 12,4 sn, tip 11,4 sn (dunk-ban 9,4, potato 6,1); tip 482 izlenmeyle serinin en yükseği. Facebook normal (7.177 ve 5.942).
- YouTube: tip %11,1, swat %8,4 izlemeye devam; aynı gün çıkan potato, five-ways, one-point de %8,7-12,8. Ülke verisi henüz yok; son 7 günde ABD %73,6, Türkiye %11,3. Format YouTube'da henüz ölçülemedi.
- YouTube saatleri (%40 üstü devam oranı): 14:00'te 5/8, 02:00'de 4/9, 20:00'de trapezoid ile 4/8, 17:00'de 1/4, 23:00'te 0/6.
- Ders: Instagram'da üç kişi savunmada olduğunu anlamadı ("I thought we were in offence", 29 beğeni). İlk cümle izleyicinin rolünü söylesin ("You are on defense").

## 31 Aralık 10:20 — "sen karar ver" formatı
- Ömer: videolar izleyiciyi içeri çekmiyor. Yeni format: kamera oyuncunun gözü, ilk saniyede iki seçenek (kurallar CLAUDE.md'de, "You decide" videos). Üç video istedi.
- Üçü de 4 mecrada zamanlandı: `sport-pick-tip` 31 Ara 17:00, `sport-pick-swat` 31 Ara 23:00, `sport-pick-run` 1 Oca 17:00. Karar ölçütü: yaklaşık bir hafta sonra kural videolarıyla karşılaştır.
- `sport-pick-run`: arkaya dönüş anında çeyrek saniye bulanık omuz görünüyor; sonraki sahnelerde dönüşte `eye` kaydırmasını iki uçta da ver.
- PC yoğunken seslendirme 30 dakikalık sınıra takılıyor (iki deneme boşa gitti).
- Meta'da ilk tıklama yalnızca sekmeyi öne getiriyor: açıklama kutusuna iki kez tıkla, metni kontrol et.

## 28 Aralık 14:55 — 5 günlük seri zamanlandı
- `sport-avery` 14:02'de elle paylaşıldı; 2 Ocak 02:00'ye kadar kalan videolar 4 mecrada zamanlandı (takvim `docs/yayin-plani.md`, bağlantılar `reports` dalında). `sport-canadiens-44` yeşil render'la 1 Ocak 14:00'e zamanlandı; seri tamam.
- Hazır ama zamanlanmamış: `sport-99-yards` (3 Ocak), `sport-music-city` (8 Ocak).
- Meta: `business.facebook.com/latest/reels_composer` tek seferde Facebook + Instagram'ı zamanlıyor; Paylaş adımında "Planla", tarih `GG.AA.YYYY` yazılır, saat ve dakika ayrı kutu. Bu yolla açıklamalar kayboldu mu diye liste yine kontrol edilir (bu sefer hepsi durdu).
- TikTok yüklemesi %99'da takılırsa sayfayı yenile, tekrar yükle, kalan taslağı sil.
- Uzun video 28 Aralık 18:20'de yayınlandı: https://youtu.be/gZYGpCYkCiA. Dosyayı Ömer yükledi, metinleri Claude girdi. YouTube'un "Yapay zeka kullanımı" sorusuna Ömer "Evet" dedi (anlatıcı yapay zeka sesi, sahneler gerçekçi); sonraki uzun videolarda da böyle.

## 28 Aralık 02:30 — 5 günlük seri kuyrukta
- Ömer günde 3 videoyu onayladı ve 5 günlük video istedi: 15 video, takvim `docs/yayin-plani.md` içinde. `sport-five-ways` hazır; kalan 14'ü PC'de sırayla render oluyor.
- Yeni 8 konu: six-fouls, dunk-ban, trapezoid, fake-goalie, bonds-walk, holy-roller, potato, one-point. Açık renk forma figürde çıplak ten gibi duruyordu; own-basket, wide-lane, steal-first, drop-kick mavi, avery, canadiens-44, trapezoid, fake-goalie yeşil oldu ve yeniden kuyruğa girdi. Yeni sahnelerde beyaz/krem forma kullanılmasın.
- `sport-canadiens-44` eski renkle render oluyordu; yeşil sahnesi main'de. Bitince `topics/done/` içinden kuyruğa geri alınacak (yayını 29 Aralık 14:00).
- Sıradaki iş: biten videoların karelerine bakmak, saat 10:00'dan sonra Mac'in Chrome'undan 4 mecrada zamanlamak.

## 28 Aralık 01:40 — kural serisi kuyrukta
- Ömer: uzun videonun kapağı "HE'S IN PRISON", video çıksın; kısa video üretimi yeniden başlasın. 296 MB'lık dosyayı YouTube'a kendisi yükler (tarayıcı eklentisi 3,8 MB taşıyor); metin `proto/upload.txt` (`long-prototype`).
- 6 yeni kural videosu yazıldı ve kuyruğa girdi: avery, canadiens-44, wide-lane, own-basket, steal-first, drop-kick (1 Ocak). Yayın sayısı ve saatler onay bekliyor (`docs/yayin-plani.md`).

## 27 Aralık 23:40 — uzun video birleşti, kısa video analizi
- Ömer: "3 hikayelik video olsun". Uzun video 7:34, `/home/claude/work/uzun-video.mp4` (açılış + traktör, Gaedel, 19-18, kapanış). Yeniden kurmak: `python3 proto/edit.py prisoner|eddie|stall|closing <çıktı>`, sonra concat. Başlık, açıklama, bölümler: `proto/upload.txt` (`long-prototype`). Kapak seçimi (A/B/C) ve yayın onayı Ömer'de.
- 4 mecra analizi: https://claude.ai/artifact/GmRaEB1Xntqg3a7histR9A. Özet: "garip ama yasal" kural videoları taşıyor; YouTube videoların yarısını neredeyse yalnız Türkiye'de gösterdi (ABD %73,5, Türkiye %8,9 izlemeye devam); TikTok ~200'de takılı. Öneri (karar Ömer'de): günde 2 video, 14:00 ve 02:00, çoğu NBA/NHL kuralı.

## 25 Aralık 14:00 — hikâye 1, 2, 3 bitti
- Bitenler: `/home/claude/work/kar-hikayesi.mp4`, `eddie-hikayesi.mp4`, `stall-hikayesi.mp4` (üçü de Ömer'e gönderildi, 2 ve 3 için görüşü bekleniyor). Filmleri `clips` dalında; yeniden kurmak: `python3 proto/edit.py <hikâye> <çıktı>` (`long-prototype`).
- Render: sahnede olmayan oyuncular artık hesaplanmıyor, yeni işlerde 24 örnek yeterli (`overrides.blender.render`).
- Sırada: 87 icing (1932), Holy Roller (1978), Avery (2008), kapanış, açılış kartlarının resimleri, birleştirme.

## 25 Aralık 04:10 — uzun video, hikâye 2 ve 3
- Dal `long-prototype`. Hikâye 1 (traktör) bitti. Hikâye 2 (Gaedel): işler `eddie`, `eddie-2`, `eddie-3`; hikâye 3 (19-18): `stall`, `stall-2`, `stall-3`; altısı da PC kuyruğunda, bitince `clips` dalında `<id>/blender.mp4`.
- Kurgu: filmleri `/home/claude/work/lp/film/eddie-1..3.mp4` ve `stall-1..3.mp4` olarak koy, `python3 proto/edit.py eddie <çıktı>` / `stall <çıktı>`. Ortak kurgu odası `proto/cut.py`, hikâyeler `proto/stories/`.
- Sesler: `call-eddie`, `call-stall` dalları (`/home/claude/work/v4`, `v5`); klipler `proto-assets-4`, `proto-assets-5`.
- Sırada: hikâye 4 (87 icing, 1932), 5 (Holy Roller, 1978), 6 (Avery, 2008), kapanış, açılış kartlarının resimleri, birleştirme. Kapak seçimi (A/B/C) Ömer'de.

## Kim, ne
- Ömer'in yüzsüz İngilizce Shorts kanalı "38 Seconds Of" (@38secondsof): YouTube, TikTok, Instagram, Facebook. Maskot "H", bio "Your brain, but bigger."
- Üretim: GitHub repo `koramazzz/shorts-factory` (Python pipeline + Node/headless-Chrome overlay, GitHub Actions'ta render). Tüm kurallar repo'daki `CLAUDE.md`'de (clean code, SOLID/DRY/YAGNI, hiçbir şey hardcode değil, Chris Beams atomik commit'ler, `gh api` REST, push: `git -c push.negotiate=true push origin main`).
- Yaklaşık 70 genel konulu video yapıldı (footage, 3d, ai). Genel üretim ve otomatik yükleme planı durduruldu.

## Şu anki yön: ABD sporları (Blender)
- Spor videoları tamamen 3D, gerçek görüntü yok. Format `blender`: render Ömer'in Windows PC'sinde (RTX 5070, OptiX), ses Chatterbox (varsayılan ses, exaggeration 0.7), figürler "B – Stilize" (yüzsüz vinil figür). Altyazı/overlay/miks CI'da.
- Worker: PC'de `C:\Users\koram\shorts-factory\worker` (logon'da başlayan Task Scheduler görevi "shorts-factory Blender worker"). Chatterbox `C:\Users\koram\chatterbox-tts`. Bu iki klasör asla taşınmaz/silinmez. `config/worker.local.json` gitignored, commit edilmez.
- Akış: konu `topics/queue/`'ya girer → CI `blender-jobs` dalına iş yazar → PC seslendirir (faster-whisper ile metin kontrolü, en fazla 3 deneme) ve render eder → `clips` dalına iter → `blender-jobs` dalındaki `blender-arrived.yml` hemen `blender.yml`'i tetikler → Render workflow videoyu ve release'i yapar. Bir video PC'de ~50 dk–2 saat.
- Spor hakları kuralları CLAUDE.md'de (lig/takım logosu, takım rengi, gerçek sporcu benzerliği yok; isim ve istatistikler kaynaklı metin olarak serbest).

## Yayınlanan 4 pilot (hepsi 4 platformda)
- `sport-fifty-39` "50 NHL Goals in 39 Games: Who Did It?" (quiz, follow) — 16 Ara.
- `sport-curveball` "Why a Curveball Drops 1 Foot Late" (loop) — 17 Ara 16:00.
- `sport-longkick` "How Midfield Became a 68-Yard Field Goal" (follow) — YT/TikTok 17 Ara 19:00, IG/FB 18 Ara.
- `sport-wilt-100` "Wilt's 100-Point Game Was Never on TV" (loop) — YT/TikTok 17 Ara 22:00, IG/FB 18 Ara.
- Ömer'in yorumu: "Bu videolar fena olmadı." Bilinen zayıf noktalar: figürün göğsü biraz büst gibi, pozlar sert, tribünler düz gri basamak.

## Yükleme nasıl yapılıyor
- Mac'teki Chrome (Claude in Chrome, "macOS" tarayıcısı) üzerinden. Windows Chrome'da kanal hesapları açık değil; şifre asla yazılmaz.
- YouTube Studio: `https://studio.youtube.com/?authuser=38secondsof@gmail.com` (aksi halde kişisel kanal açılır). TikTok Studio, instagram.com (38secondsof), facebook.com/reels/create (sayfa olarak, maskot avatar).
- Eklenti en fazla 3,8 MB dosya taşır: videolar x265 2-pass ile ~3,5 MB'a sıkıştırılıyor (1080x1920, kalite yeterli).
- YouTube ve TikTok'ta zamanlama var; Instagram/Facebook web'de yok, o saatte elle paylaşılıyor → Mac uyanık ve Chrome açık olmalı.
- AI etiketi kapalı (3D animasyon); YouTube "çocuklara özel değil".
- TikTok'ta eski plandan kalan genel videolar zamanlı olabilir.

## Güncelleme: 22 Aralık öğlen
- Ömer seri üretimi başlattı: günde 5 video, 4 platform. Plan, saatler ve konu havuzu: `docs/yayin-plani.md`. Limit sorunu yok.
- PC'de mümkün olduğunca GPU: render, denoise ve Chatterbox GPU'da, video kodlama NVENC (yedek x264), Blender en fazla 4 CPU çekirdeği. Worker ayarı açılışta okur; ayar değişince worker bir kez yeniden başlamalı.
- Yeni video yazmak artık hızlı: sahne `CFG` anahtarlarıyla yönetilir (`lib/keys.py`, `lib/director.py`), grafikler `topic.json`'da veri (`overlay: "doc"`), oyuncular kitlerde (atıcı/vurucu/koşucu, koşan-atan-yakalayan futbolcu, tekmeci, patenci, kaleci), tribünler dolu.
- Ses: satır sonunda tek başına kısa cümle ya da rakam ("Gone.", "0.4.", "hits 0?") bırakma; Chatterbox uzatıyor. Yanlış duyulan sayı artık geçmez.
- Analiz panosu: https://claude.ai/artifact/HkZ8Z7M43ryaNwjNPtG6CD (65 video; spor videoları izlenmenin %37'si; ilk 2 saniyede büyük yazı ve aydınlık sahne tutuyor).

## Güncelleme: 22 Aralık gece
- 38 Seconds Of: yalnızca 3D spor videosu, günde 5. Ömer PC'nin başında değilken yüklemeler Mac'teki Chrome'dan yapılır; PC açık kaldıkça render sürer.
- Yeni kanal (hesapları Ömer açacak): piksel futbol golleri, günde 5; dün akşamın golleri ve efsane goller. Örnek: Instagram `macakactr`. NBA/NFL sonra, gerekirse ayrı kanal.
- Piksel gol tarifi: 16-19 sn, gerçek tempoda; oyuncu ve top yolları golün gerçek görüntüsünden kare kare saha koordinatına çevrilir; ekranda yalnızca skor tabelası; ses yalnızca topla aynı anda giden canlı anlatım ve tribün (anlatım tribünden ~12-14 dB yüksek, 8 kHz üstü yok), müzik ve yazı yok. Oyuncular ve saha bizim çizimimiz; orijinal yayın sesi ve arma kullanılmaz.
- PC'den yalnızca ses almak için: `renderer/blender/voice_only.py` sahneli, 64x112 ve 1 fps'lik iş; sonuç `clips` dalında `<id>/narration.flac`.
- Piksel gol prototipi `pixel-prototype` dalında (figür, motor, ses, Tzolis golü). Figür: kısa ve tıknaz, köşeli saç bloğu, geniş gövde, kısa bacak, 135x240 ızgara. Ömer onaylayınca repoya testleriyle taşınacak.
- Spiker ve gol inceleme Gemini ile (`GEMINI_API_KEY` GitHub secret'ı): `goals/<id>/call.json` seslendirilir (dal `call-<id>`), `goals/<id>/watch.json` maç görüntüsünü izletip kim ne yaptı diye sorar (dal `watch-<id>`). Gemini ince ayrıntıda yanılıyor (kaleci adı, şutun yüksekliği), maç haberleriyle karşılaştır.
- Ömer'in spiker tarifi (23 Ara): önemli olan anlık hareketler. Her hareketi güzelliğiyle söyle ("Rice'ın güzel uzun topu, Tzolis çok güzel indirdi, Gabriel'den geri pas, Tzolis içeri giriyor ve sonra..."), coşku baştan bağırarak değil zamanla yükselsin. Bu tarifle yazılan tzolis-v7 23 Aralık 11:05'te gönderildi (A `en-gb-tutor-9` önerim, B `en-gb-training-1`); seçimi ve yorumu bekleniyor. Ses seviyesi de golle birlikte yükselir (`place.py` QUIET), miks `loudnorm` ile değil sabit kazançla yapılır, yoksa yükseliş düzleşir.
- Gemini ücretsiz seslendirme sınırı günde 10 istek (Türkiye saatiyle 11:00 gibi yenilenir): gol başına tek ses, en fazla bir tekrar. Spiker metni bizim, orijinal metin kopyalanmaz; ilk saniyeden konuşur, golde bağırır .
- Meta Business Suite Reels açıklamasını zamanlarken çoğu kez kaydetmiyor (26 Aralık'ın 5 videosunda hiçbiri kalmadı): planladıktan sonra listeyi yenileyip kontrol et, eksikse her gönderide "Gönderiyi yönet > düzenle" ile ekle (Instagram ve Facebook ayrı ayrı).

## Açık işler / sonraki adımlar
- Ömer 19 Ara gece 8–10 spor videosu istedi, sonra "şimdilik dur, limit harcamayalım" dedi; işler durduruldu. Repo'da kalan: boş taslak `topics/drafts/sport-tennis-net` (gece partisi için açılmıştı) ve eski `topics/drafts/earth-v7`.
- Gece partisi planı (yeniden başlarsa): üç paralel kulvar: beyzbol+hokey, NFL+NBA, yeni kitler (tenis, golf, futbol; her biri `renderer/blender/sports/` altında gerçek ölçekli yeni modül). Türler dönüşümlü: bilim/kural, rekor/ölçek, efsane an, quiz "Who did this?" (sport-fifty-39 gibi sesli 3-2-1 geri sayımla). Her video `blender` formatında, yt-script hook skoru eşiği, kaynaklı rakamlar, 28–40 sn anlatım, kuyruğa almadan önce bpy ile düşük çözünürlüklü kare kontrolü; hazır olan hemen kuyruğa.
- Karar bekleyen: spor videoları aynı kanalda mı devam, yeni kanal mı? (Şimdilik aynı kanalda test edildi.) Performansa bakarak karar verilecek.
- Limit önemli: Ömer limit harcamak istemediğini söyledi; büyük üretimden önce ona sor.
- İleriye bırakılan fikirler: çocuk kanalı, Minecraft/GTA6 kanalları, "AI güncel durumda ne yapıyor" kanalı.
- 23 Aralık 11:53: Ömer Shorts/piksel işinin olmayacağını düşünüyor, YouTube'a uzun video istiyor ve yt-* becerilerinin tam kullanılmasını istedi. Piksel goller durdu. İlk uzun videonun araştırması, paketi, senaryosu ve planı claude.ai dokümanında: https://claude.ai/artifact/De2x8zEjXntCHL9DoNECCH ("6 Times Someone Outsmarted an Entire League"). Onayı bekleniyor; onaydan önce 27 Aralık için yeni Shorts konusu yazma, sayıyı ona sor.
- 23 Aralık 12:07: Ömer uzun videonun senaryosunu ve başlığını onayladı, Shorts beklemede (26 Aralık'ın 5 videosu çıkar, yenisi yazılmaz). İlk parça `outsmart-tractor` (açılış + traktör, yaklaşık 1 dakika, yatay) PC sırasının başında; CLAUDE.md "Long videos" bölümü nasıl yapıldığını anlatır. O onaylayınca sıradaki parçalar: strike zone, 19-18, 87 icing, Holy Roller, Avery, traktörün sonu (Shula, sürücü, yasak), açılış ve kapanış; sonra parçaları birleştiren adım yazılacak.
- 23 Aralık 14:38: `outsmart-tractor` denemesi render oldu ve Ömer'e gönderildi, ses/görüntü/tempo onayı bekleniyor. Ölçüm: anlatıcı dakikada 205 kelime okudu (plan 150), 50 saniye sürdü; bu hızla bütün senaryo 6 dakika 15 saniye olur. Öneri: sesi yavaşlatıp duraklar eklemek.
- 23 Aralık 15:35: Ömer yatay denemeyi beğenmedi ("çok ai duruyor, kimse izlemez"). Bu görünümle devam etme. Ölçüm: izlenen 3D kanallar (fern, Primal Space, Blackfiles, 3DCrash) gerçek yüz, isim ve sinematik ışık kullanıyor; NFL'de izlenenler (Troybert, REBOUND, Football Explainer) gerçek arşiv fotoğrafı ve kolaj; sporda 3D maç canlandıran küçük kanallar 43-849 izlenmede. Öneri: arşiv fotoğrafı/gazete kolajı + 3D yalnızca oyunun kendisi için. Cevabı bekleniyor.
- 23 Aralık 15:39: Ömer "ışık da önemli anlatım da" dedi. Yeni stil denemesi `long-prototype` dalında: sahne `renderer/blender/scenes/prisoner.py` (arkadan ışık, sis, kışlık giysi, 24 kare), kurgu `proto/edit.py` (gerçek klipler, stadyumun NASA fotoğrafı, ortam sesi), anlatıcı Gemini (`goals/prisoner/call.json`; Charon A, Algenib B), hikâye mahkûm sürücünün gözünden. PC'de `prisoner` işi render sırasında; bitince `proto/edit.py charon <blender.mp4> <çıktı>` ile birleştir, gönder. Gerçek kişilerin webden bulunan fotoğrafları indirilip videoya konmaz; Ömer kendisi verirse konabilir.
- 23 Aralık 18:10: 26 Aralık'ın 5 Shorts'u YouTube, TikTok, Instagram ve Facebook'ta zamanlandı (son video 27 Aralık 02:00). Hazır ama zamanlanmamış: five-ways (31 Aralık), 99-yards (3 Ocak), music-city (8 Ocak).
- 23 Aralık 18:50: yeni stil denemesi (`yeni-stil-deneme.mp4`, 63 sn, anlatıcı A) Ömer'e gönderildi; görüntü, ışık ve anlatım için görüşü bekleniyor. Onaylarsa uzun videonun diğer parçaları bu stilde yapılır.
- 23 Aralık 18:49: Ömer yeni stil için: "yüzlerin olmaması kötü duruyor, A iyi ama seste yoğunluk yok, arka ses çok fazla, yüz eklemeliyiz". `long-prototype` dalında yapıldı: gerçek insan yüzlü, giysili ve mimikli kişiler (`lib/person.py`, `assets/people`, `tools/bake_people.py`; MakeHuman, CC0; yüzler uydurma, kimseye benzetilmez), A'nın daha yoğun yeni okuması (`call-prisoner` dalı, `/home/claude/work/v2/charon`), ağır ses zinciri ve anlatımın 24 dB altında arka ses (`proto/edit.py` VOICE_CHAIN, BEDS). `prisoner` işi 19:50'de PC'de render'a girdi. Bitince: `python3 proto/edit.py /home/claude/work/v2/charon <blender.mp4> <çıktı>`.
- 23 Aralık 20:15: Ömer'in isteğiyle az izlenen eski bilim/tarih videoları silindi (YouTube 60, Instagram 47, Facebook 58, TikTok 18); spor videoları kaldı. Facebook ve TikTok'takiler 30 gün geri alınabilir.
- 23 Aralık 21:30: yüzlü sürüm (`yeni-stil-yuzlu.mp4`, 59 sn) Ömer'e gönderildi, görüşü bekleniyor. Yeni ses için 20:27'de "şu an okey gibi" dedi.
- 24 Aralık 18:55: uzun videonun 1. hikâyesi (karda traktör ve mahkûm) baştan sona bitti, Ömer'e gönderildi (`kar-hikayesi.mp4`, 1:45), stil için görüşü bekleniyor. `long-prototype` dalı: `scenes/prisoner.py` + `scenes/prisoner_2.py`, kurgu `proto/edit.py <ses1,ses2> <film1,film2> <çıktı>`; işler PC'de `prisoner` ve `prisoner-2` (ikisi 1,5-2,5 saat sürdü). Bilinen zayıf an: vuruşta top direklerin arasından küçük ve hızlı geçiyor. Onaylarsa sıradaki hikâyeler: strike zone, 19-18, 87 icing, Holy Roller, Avery; sonra açılış, kapanış ve birleştirme.
- 24 Aralık 21:40: Ömer 1. hikâyeyi beğendi ("ilgimi çekti, daha ilgi çekici olabilir"; "başlangıçta tutmak önemli"), zayıf yerlerin düzeltilmesini istedi. Yapıldı ve gönderildi: 30 saniyelik yeni açılış (bilmece + 6 kart), yavaş çekim vuruş, yüzlerin arkasında ışıklar (`scenes/prisoner_3.py`, iş `prisoner-3`); film 2:09. Kurgu: `proto/edit.py v0,v2b,v3 1.mp4,2.mp4,3.mp4`. Kapaklar: `proto/thumb.py` + `proto/cover.py` (A "A TRACTOR?", B "HE'S IN PRISON", C "100% LEGAL"; önerim C), seçimi bekleniyor. Sonra sıradaki 5 hikâye; hazır olunca açılıştaki kartların arkasına onların görüntüleri konur.
- 1 Ocak 22:50: Ömer'in 10:21 onayıyla 6 yeni "Sen karar ver" yazıldı (3 NFL, NBA, MLB, NHL; hepsi takip çağrısıyla biter). sideline, miss, stop ve 99-yards dört platformda planlandı; safety, drop ve leave PC'de render sırasında (saatleri `docs/yayin-plani.md`). Profil biyografileri hâlâ bilim kanalı gibi; yeni metin önerildi, onayı bekleniyor.
- Meta Reels açıklaması: metni yazdıktan sonra boş bir yere tıkla, "İleri"ye gerçek fareyle bas; JS ile basınca açıklama kaydedilmiyor. Planladıktan sonra listeye bak; eksikse satırın "..." menüsü > Gönderiyi yönet > düzenle.
