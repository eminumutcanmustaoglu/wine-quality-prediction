# Kırmızı Şarap Kalitesi Tahmini

UCI Wine Quality veri kümesini kullanarak fizikokimyasal ölçümlerden duyusal kalite puanını tahmin eden, tekrar çalıştırılabilir bir makine öğrenmesi projesi.

## GitHub deposu

Kod ve teslim dosyaları için depo adresi: https://github.com/eminumutcanmustaoglu/wine-quality-prediction

Depoyu klonlamak için:

```bash
git clone https://github.com/eminumutcanmustaoglu/wine-quality-prediction.git
cd wine-quality-prediction
```

## Teslim raporu

Biçimlendirilmiş Word raporu: [Şarap Kalitesi Proje Raporu](Şarap_Kalitesi_Proje_Raporu_Emin.docx). Rapor; problem tanımı, veri özellikleri, kalite dağılımı grafiği, ön işleme, model seçimi, değerlendirme, hata analizi ve sınırlılıkları içerir. Kod GitHub Actions üzerinde çalıştırılmış; rapordaki model metrikleri bu çalıştırmadan alınmıştır.

`create_report.py`, `outputs/model_metrikleri.csv` varsa sonuç tablosunu ve yorumunu gerçek metriklerle güncelleyerek Word raporunu ve gömülü grafikleri yeniden üretir.

## Çalıştırma

Python 3.10 veya üzeri ve internet bağlantısı gerekir. Proje klasöründe:

```bash
python -m pip install -r requirements.txt
python wine_quality.py
python create_report.py
```

İlk çalıştırmada veri UCI arşivinden indirilir ve `data/` klasörüne kaydedilir. `wine_quality.py`, `outputs/` içinde metrikleri, grafikleri ve ölçülen sonuçlarla doldurulmuş `rapor.md` dosyasını oluşturur. Ardından `create_report.py`, metrik tablosunu Word raporuna aktarır. GitHub Actions her `main` push'unda analizi çalıştırıp çıktı dosyalarını artifact olarak saklar.

Son başarılı model karşılaştırmasında Random Forest MAE 0.431, RMSE 0.558 ve R² 0.523; doğrusal regresyon MAE 0.504, RMSE 0.625 ve R² 0.403; ortalama tabanı MAE 0.685, RMSE 0.811 ve R² −0.006 elde etti. Bunlar sabit `%80/%20` bölme ve `random_state=42` ile alınmış tek test sonucudur.

## Problem ve kapsam

- **Problem türü:** Denetimli regresyon.
- **Hedef:** Uzman tadımcıların verdiği 0–10 kalite puanı.
- **Girdiler:** 11 fizikokimyasal ölçüm.
- **Modeller:** Ortalama tahmin tabanı, doğrusal regresyon ve Random Forest regresyonu.
- **Bölme:** Sabit rastgele tohumla %80 eğitim / %20 test.
- **Ölçütler:** MAE, RMSE ve R². Daha düşük MAE/RMSE, daha yüksek R² daha iyidir.

Bu çalışma kaliteyi yalnızca laboratuvar ölçümlerinden tahmin eder; uzman değerlendirmesinin yerini almaz. Veri kümesi Kuzey Portekiz'deki Vinho Verde kırmızı şarap örneklerine aittir.
