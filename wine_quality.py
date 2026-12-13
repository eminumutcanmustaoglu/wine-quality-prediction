"""UCI kırmızı şarap kalitesi veri kümesi için uçtan uca regresyon çalışması."""

from __future__ import annotations

import io
import json
import urllib.request
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"
ZIP_URL = "https://archive.ics.uci.edu/static/public/186/wine+quality.zip"
CSV_NAME = "winequality-red.csv"
TARGET = "quality"
SEED = 42


def load_data() -> pd.DataFrame:
    DATA_DIR.mkdir(exist_ok=True)
    csv_path = DATA_DIR / CSV_NAME
    if not csv_path.exists():
        print("UCI veri kümesi indiriliyor...")
        request = urllib.request.Request(ZIP_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=45) as response:
            archive_bytes = response.read()
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            member = next(name for name in archive.namelist() if name.endswith(CSV_NAME))
            csv_path.write_bytes(archive.read(member))
    return pd.read_csv(csv_path, sep=";")


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    df = load_data()
    if TARGET not in df.columns:
        raise ValueError(f"Beklenen hedef sütunu bulunamadı: {TARGET}")

    X = df.drop(columns=TARGET)
    y = df[TARGET]
    x_train, x_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=SEED
    )

    models = {
        "Ortalama tahmin tabanı": DummyRegressor(strategy="mean"),
        "Doğrusal Regresyon": make_pipeline(
            SimpleImputer(strategy="median"), StandardScaler(), LinearRegression()
        ),
        "Random Forest": make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestRegressor(
                n_estimators=400, min_samples_leaf=2, random_state=SEED, n_jobs=-1
            ),
        ),
    }

    rows = []
    fitted = {}
    for name, model in models.items():
        model.fit(x_train, y_train)
        pred = model.predict(x_test)
        rows.append(
            {
                "Model": name,
                "MAE": mean_absolute_error(y_test, pred),
                "RMSE": mean_squared_error(y_test, pred) ** 0.5,
                "R2": r2_score(y_test, pred),
            }
        )
        fitted[name] = (model, pred)

    scores = pd.DataFrame(rows).sort_values("MAE").reset_index(drop=True)
    scores.to_csv(OUT_DIR / "model_metrikleri.csv", index=False, float_format="%.4f")

    quality_counts = df[TARGET].value_counts().sort_index()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    quality_counts.plot(kind="bar", ax=axes[0], color="#315d8a")
    axes[0].set(title="Kalite puanlarının dağılımı", xlabel="Kalite puanı", ylabel="Örnek sayısı")
    axes[0].tick_params(axis="x", rotation=0)
    corr = df.corr(numeric_only=True)[TARGET].drop(TARGET).sort_values()
    corr.plot(kind="barh", ax=axes[1], color=["#b6483f" if v < 0 else "#315d8a" for v in corr])
    axes[1].set(title="Özelliklerin kaliteyle korelasyonu", xlabel="Pearson korelasyonu")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "kesif_grafikleri.png", dpi=160)
    plt.close(fig)

    best_name = scores.iloc[0]["Model"]
    best = scores.iloc[0]
    pred = fitted[best_name][1]
    error = y_test.to_numpy() - pred
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.scatter(y_test, pred, alpha=0.55, color="#315d8a", edgecolor="none")
    low, high = min(y_test.min(), pred.min()), max(y_test.max(), pred.max())
    ax.plot([low, high], [low, high], linestyle="--", color="#b6483f")
    ax.set(title=f"Gerçek ve tahmin edilen kalite — {best_name}", xlabel="Gerçek puan", ylabel="Tahmin puanı")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "tahmin_karsilastirma.png", dpi=160)
    plt.close(fig)

    metrics_json = {
        "rows": len(df),
        "features": len(X.columns),
        "missing_cells": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "train_rows": len(x_train),
        "test_rows": len(x_test),
        "quality_min": int(y.min()),
        "quality_max": int(y.max()),
        "quality_mean": float(y.mean()),
        "quality_counts": {str(k): int(v) for k, v in quality_counts.items()},
        "correlations": {str(k): float(v) for k, v in corr.items()},
        "scores": scores.to_dict(orient="records"),
        "best_model": best_name,
        "best_mae": float(best["MAE"]),
        "best_rmse": float(best["RMSE"]),
        "best_r2": float(best["R2"]),
        "best_error_mean": float(error.mean()),
        "best_error_std": float(error.std()),
    }
    (OUT_DIR / "sonuclar.json").write_text(
        json.dumps(metrics_json, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    score_table = scores.to_markdown(index=False, floatfmt=".3f")
    top_corr = corr.sort_values(key=lambda s: s.abs(), ascending=False).head(3)
    corr_text = ", ".join(f"{name} ({value:+.3f})" for name, value in top_corr.items())
    report = f"""# Şarap Kalitesi Tahmini — Proje Raporu

## 1. Proje başlığı ve amacı

Bu projede kırmızı Vinho Verde şaraplarının laboratuvar ölçümlerinden uzman tadımcıların verdiği kalite puanını tahmin eden regresyon modelleri geliştirilmiştir. Amaç, ölçümlerin puanla ilişkisini incelemek ve temel modellerin test verisindeki tahmin hatasını karşılaştırmaktır.

## 2. Problem tanımı

Girdi olarak sabit asitlik, uçucu asitlik, sitrik asit, artık şeker, klorür, serbest ve toplam kükürt dioksit, yoğunluk, pH, sülfat ve alkol kullanılır. Hedef, 0–10 aralığındaki duyusal kalite puanıdır. Puan sayısal bir çıktı olduğundan problem regresyon olarak ele alınmıştır. Tahminler kalite kontrolü için destekleyici olabilir; duyusal panelin yerine geçmez.

## 3. Veri seti

UCI Machine Learning Repository'deki Wine Quality veri kümesinin yalnızca kırmızı şarap bölümü kullanılmıştır. Veri kümesinde **{len(df):,}** satır ve **{len(X)}** girdi değişkeni vardır. Hedef puan aralığı **{y.min()}–{y.max()}**, ortalaması **{y.mean():.2f}**'tir. Eksik hücre sayısı **{int(df.isna().sum().sum())}**, yinelenen satır sayısı **{int(df.duplicated().sum())}** olarak gözlenmiştir. Kalite puanlarının dağılımı `kesif_grafikleri.png` içinde gösterilmiştir.

## 4. Veri analizi ve ön işleme

CSV dosyası noktalı virgülle ayrılmış biçimde okunmuştur. Hedef sütunu özelliklerden ayrılmış; veriler rastgele tohum 42 ile eğitim (%80) ve test (%20) olarak bölünmüştür (eğitim: **{len(x_train):,}**, test: **{len(x_test):,}**). Olası eksik sayısal değerler eğitim verisinin medyanıyla tamamlanır. Doğrusal regresyon hattında özellikler standardize edilir. Aykırı değerler otomatik silinmemiştir; fiziksel olarak gerçek ölçümler olabileceklerinden etkileri model hataları ve grafikler üzerinden değerlendirilmelidir. Kalite sınıfları dengesizdir; bu, puan dağılımı grafiğinde dikkate alınmalıdır.

Kalite ile mutlak korelasyonu en yüksek görünen üç özellik: **{corr_text}**. Korelasyon tek başına nedensellik göstermez.

## 5. Model ve yöntem

Karşılaştırma için üç yöntem kullanılmıştır: (1) bütün örneklere eğitim kümesinin ortalamasını veren basit taban, (2) ölçekleme içeren doğrusal regresyon, (3) 400 ağaçlı Random Forest regresyonu. Modeller aynı eğitim/test bölmesinde eğitilip değerlendirilmiştir. Model veya eşik seçimi test kümesine bakılarak yapılmamıştır; sonuçlar tek sabit bölmenin performansıdır.

## 6. Değerlendirme sonuçları

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
{score_table.replace(chr(10), chr(10))}

Bu çalıştırmada en düşük MAE veren model **{best_name}** olmuştur (MAE={best['MAE']:.3f}, RMSE={best['RMSE']:.3f}, R²={best['R2']:.3f}). Ortalama mutlak hata, tahminlerin gerçek puandan ortalama kaç puan saptığını ifade eder. RMSE büyük hataları daha fazla cezalandırır. R², test hedefindeki değişimin model tarafından açıklanan oranını özetler; negatif değer, ortalama tahmin tabanından daha kötü sonuç anlamına gelebilir. `tahmin_karsilastirma.png`, tahminlerin gerçek puanlara yakınlığını gösterir.

## 7. Hata analizi ve sınırlılıklar

Test kümesindeki hata ortalaması {error.mean():.3f}, hata standart sapması {error.std():.3f}'tir (hata = gerçek − tahmin). Puanlar ayrık ve dengesiz dağıldığından, modelin yoğun görülen orta puanlarda daha iyi, az görülen uç puanlarda daha zayıf olması beklenebilir; grafik ve sınıf bazlı hatalar incelenmelidir. Tek rastgele bölme sonuç değişkenliği hakkında tam bilgi vermez. Veri yalnızca belirli bir bölge ve ürün türünü kapsar; üretici, üzüm çeşidi, fiyat gibi alanlar bulunmaz. Fizikokimyasal ölçümlerden tat algısına genelleme sınırlıdır.

## 8. Sonuç ve geliştirme önerileri

Bu deney, kimyasal ölçümlerle duyusal kalite puanı arasında tahmin edilebilir bir ilişki olup olmadığını aynı test kümesinde karşılaştırmıştır. En düşük MAE'li model aday olarak raporlanmıştır; tek bölme kesin üstünlük kanıtı sayılmamalıdır. İleride tekrarlı çapraz doğrulama, hiperparametre araması, ordinal sınıflandırma, sınıf ağırlıkları veya puan aralıklarına göre hata analizi uygulanabilir. Veri kullanım lisansı ve atıf koşulları kaynak sayfasından kontrol edilmelidir.

## Kaynakça

- Cortez, P. ve diğerleri (2009). *Modeling wine preferences by data mining from physicochemical properties*. Decision Support Systems, 47(4), 547–553. DOI: 10.1016/j.dss.2009.05.016.
- UCI Machine Learning Repository, Wine Quality: https://archive.ics.uci.edu/dataset/186/wine+quality
- Veri indirme adresi: {ZIP_URL}

## Ek: tekrar üretilebilirlik

Python 3.10+, `requirements.txt` paketleri, sabit `random_state=42`. `python wine_quality.py` komutu metrik CSV'sini, JSON sonuçlarını ve iki grafiği üretir.
"""
    (OUT_DIR / "rapor.md").write_text(report, encoding="utf-8")
    print(scores.to_string(index=False, float_format=lambda value: f"{value:.3f}"))
    print(f"\nRapor ve çıktılar oluşturuldu: {OUT_DIR}")


if __name__ == "__main__":
    main()
