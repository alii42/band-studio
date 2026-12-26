# Band Studio — Günüm

Android Termux (Python 3.11+), internet veya BLE gerektirmez. Güvenilir takvimden elle vakit girişi veya isteğe bağlı AlAdhan aylık hesaplama (yöntem 13; resmî Diyanet takvimi değildir) kullanılabilir. Hesaplanan vakitler önizlenir, kaynak etiketiyle kaydedilir ve elle girilmiş vakitler korunur. AlAdhan bağlantısı internet gerektirir; canlı API bu çalışma ortamında test edilmemiştir. Belgeler: https://aladhan.com/prayer-times-api . Görev, ders, günlük/haftalık program ve hatırlatmalar yerel JSON'da saklanır. iPhone takvimine 31 günlük ICS aktarımı, her olay için VALARM içerir. Bu bir cihaz uygulaması veya otomatik bileklik senkronizasyonu değildir.

```sh
cd ~/band8-lab/band-studio
python companion/server.py
```

Termux sistem/Python saat dilimi verisi yoksa yeni Türkiye kayıtları için UTC+03 kullanılır (2017 ve sonrası). Tarihsel veya farklı bölgeler için `python -m pip install tzdata` ile IANA verisini kurun. Resmî saat dilimi değişikliklerinde tzdata güncellenmelidir.

Android tarayıcısında http://127.0.0.1:8765 açılır. Veri varsayılan olarak ~/.band-studio/planner.json altında kalır. iPhone'a aktarım için arayüzden ICS indirilir ve iPhone Takvim'e içe aktarılır. iPhone Takvim bildirimleri ve Mi Fitness bildirim iletimi kullanıcı tarafından etkinleştirilmelidir; iOS aktarımı ve fiziksel Band 8 üzerinde henüz test edilmemiştir. Aynı takvimin tekrar içe aktarılması bazı takvim uygulamalarında çift kayıt oluşturabilir. Android tabletin bildirimleri iPhone'a eşleştirilmiş bilekliğe doğrudan gitmez.

```sh
python -m unittest discover -s companion -v
```

Cihaz eşleştirmesi, auth key, firmware ve BLE üzerinde işlem yapılmaz.

## Otomatik İstanbul namaz takvimi (iPhone)

Takvim URL'si: https://raw.githubusercontent.com/alii42/band-studio/main/feeds/istanbul.ics

GitHub Actions günlük olarak 7 geçmiş + 90 gelecek gün için İstanbul namaz vakitlerini alır; tamamı doğrulanmadan eski dosyanın üzerine yazılmaz. Bu kaynak halka açık genel şehir takvimidir, kişisel program veya görevler içermez. AlAdhan yöntem 13, standart ikindi hesaplanır; resmî Diyanet vakitleri değildir. Güneş yalnızca gösterilir, beş vakitte uyarı vardır.

iPhone Takvim → Takvimler → Takvim Ekle → Abone Olunan Takvim Ekle → URL. Takvimin bilgi ekranından etkinlik uyarıları açılır. iOS yenileme zamanını kendi belirler; çevrimdışı önceden senkronize edilmiş kayıtlar kullanılabilir. Mi Fitness bildirim aktarımı ayrıca etkin olmalıdır; fiziksel Band 8 ile doğrulanmamıştır. Önceden içe aktarılan kayıtlar otomatik silinmez.
