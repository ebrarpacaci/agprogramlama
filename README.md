# Metrobüs Kalabalık Yönetim Simülasyonu

Bu proje, hocanın istediği şekilde **her ana bileşeni ayrı Python dosyasındaki ayrı bir class** ile tasarlanmıştır.
Her süreç ayrı terminalde çalışır ve TCP socket üzerinden haberleşir.

## Dosya Yapısı

```text
metrobus_sim_fixed/
├── config.py
├── socket_utils.py
├── nvr_camera.py       -> class NvrCamera
├── crowd_detector.py   -> class CrowdDetector
├── control_center.py   -> class ControlCenter
├── metrobus.py         -> class Metrobus
└── README.md
```

## Sistem Akışı

```text
NvrCamera  ->  CrowdDetector  ->  ControlCenter  ->  Metrobus
   |               |                   |                 |
 random veri     analiz             araç seçimi       hareket simülasyonu
```

## Senaryo

- NVR kameraları metrobüs duraklarındaki kalabalığı rastgele üretir.
- CrowdDetector bu veriyi analiz eder.
- Kalabalık **YÜKSEK (71-100)** veya **KRİTİK (101+)** ise merkeze uyarı gönderir.
- Merkez uygun metrobüsü seçer ve ilgili istasyona yönlendirir.
- Metrobus sınıfı bu görevi ve yolculuğu simüle eder.

## Başlatma Sırası

Dört ayrı terminal açın:

### Terminal 1
```bash
python metrobus.py
```

### Terminal 2
```bash
python control_center.py
```

### Terminal 3
```bash
python crowd_detector.py
```

### Terminal 4
```bash
python nvr_camera.py
```

## Önemli Not

Bu sürümde socket haberleşmesi satır sonlu JSON ile yapılır.
Böylece önceki sürümde oluşabilecek karşılıklı bekleme / kilitlenme problemi giderilmiştir.
