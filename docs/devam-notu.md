# 38 Seconds Of — devam notu (22 Aralık 2026)

Bu not, önceki uzun sohbeti yeni bir sohbette aynen sürdürmek için yazıldı. Yeni sohbetteki Claude: önce bunu oku, sonra repo'daki CLAUDE.md'yi oku. Ömer kısa Türkçe yazar, sen de kısa Türkçe cevap ver. Karar onunsa (içerik, kanal yönü, para) soru kutusuyla sor; diğer her şeyde makul varsayılanı seç ve söyle.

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

## Açık işler / sonraki adımlar
- Ömer 19 Ara gece 8–10 spor videosu istedi, sonra "şimdilik dur, limit harcamayalım" dedi; işler durduruldu. Repo'da kalan: boş taslak `topics/drafts/sport-tennis-net` (gece partisi için açılmıştı) ve eski `topics/drafts/earth-v7`.
- Gece partisi planı (yeniden başlarsa): üç paralel kulvar: beyzbol+hokey, NFL+NBA, yeni kitler (tenis, golf, futbol; her biri `renderer/blender/sports/` altında gerçek ölçekli yeni modül). Türler dönüşümlü: bilim/kural, rekor/ölçek, efsane an, quiz "Who did this?" (sport-fifty-39 gibi sesli 3-2-1 geri sayımla). Her video `blender` formatında, yt-script hook skoru eşiği, kaynaklı rakamlar, 28–40 sn anlatım, kuyruğa almadan önce bpy ile düşük çözünürlüklü kare kontrolü; hazır olan hemen kuyruğa.
- Karar bekleyen: spor videoları aynı kanalda mı devam, yeni kanal mı? (Şimdilik aynı kanalda test edildi.) Performansa bakarak karar verilecek.
- Limit önemli: Ömer limit harcamak istemediğini söyledi; büyük üretimden önce ona sor.
- İleriye bırakılan fikirler: çocuk kanalı, Minecraft/GTA6 kanalları, "AI güncel durumda ne yapıyor" kanalı.
