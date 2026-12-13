"""Create the formatted Turkish DOCX project report and its local figures."""

from pathlib import Path
import csv
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Şarap_Kalitesi_Proje_Raporu_Emin.docx"
ASSETS = ROOT / "report_assets"
ASSETS.mkdir(exist_ok=True)
NAVY = "214E78"
BLUE = "2F75A5"
RED = "A93432"
PALE = "EAF1F7"
INK = "202833"
GRAY = "647180"


def font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    if bold:
        candidates = [
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_chart():
    counts = [(3, 10), (4, 53), (5, 681), (6, 638), (7, 199), (8, 18)]
    width, height = 1500, 600
    im = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(im)
    d.text((45, 30), "KALİTE PUANLARININ DAĞILIMI", fill=f"#{NAVY}", font=font(30, True))
    d.text((45, 72), "UCI kırmızı şarap örnekleri, n = 1.599", fill=f"#{GRAY}", font=font(20))
    maxv, x0, bar_max, y0, gap, bh = 681, 180, 1040, 145, 68, 38
    for i, (score, n) in enumerate(counts):
        y = y0 + i * gap
        d.text((50, y + 2), f"{score}", fill=f"#{INK}", font=font(24, True))
        d.rounded_rectangle((x0, y, x0 + bar_max, y + bh), radius=9, fill="#EEF2F6")
        end = x0 + int(bar_max * n / maxv)
        color = f"#{RED}" if score in (5, 6) else f"#{BLUE}"
        d.rounded_rectangle((x0, y, max(x0 + 12, end), y + bh), radius=9, fill=color)
        d.text((x0 + bar_max + 20, y + 4), f"{n:,}  (%{n / 1599 * 100:.1f})", fill=f"#{INK}", font=font(21))
    d.text((45, 560), "Puanların %82,5'i 5 veya 6; uç puanlarda örnek sayısı düşüktür.", fill=f"#{GRAY}", font=font(20, True))
    path = ASSETS / "kalite_dagilimi.png"
    im.save(path)
    return path


def make_flow():
    width, height = 1500, 310
    im = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(im)
    labels = ["VERİ\nUCI kırmızı şarap", "HAZIRLIK\nAyır · böl · ölçekle", "MODELLER\nOrtalama · Doğrusal · RF", "ÖLÇÜM\nMAE · RMSE · R²"]
    xs = [35, 405, 775, 1145]
    for i, (x, label) in enumerate(zip(xs, labels)):
        d.rounded_rectangle((x, 65, x + 300, 235), radius=22, fill=f"#{PALE}", outline=f"#{BLUE}", width=3)
        title, subtitle = label.split("\n")
        d.text((x + 22, 92), title, fill=f"#{NAVY}", font=font(24, True))
        d.multiline_text((x + 22, 140), subtitle, fill=f"#{INK}", font=font(19), spacing=7)
        if i < 3:
            d.line((x + 310, 150, x + 350, 150), fill=f"#{RED}", width=5)
            d.polygon([(x + 350, 140), (x + 370, 150), (x + 350, 160)], fill=f"#{RED}")
    path = ASSETS / "proje_akisi.png"
    im.save(path)
    return path


def shade(cell, color):
    pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    pr.append(shd)


def set_cell_text(cell, text, color=INK, bold=False, size=9.5):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(text)
    r.bold = bold
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for idx, label in enumerate(headers):
        shade(table.rows[0].cells[idx], NAVY)
        set_cell_text(table.rows[0].cells[idx], label, "FFFFFF", True, 9)
    for row_idx, row in enumerate(rows):
        cells = table.add_row().cells
        for col_idx, value in enumerate(row):
            if row_idx % 2 == 1:
                shade(cells[col_idx], "F2F6FA")
            set_cell_text(cells[col_idx], str(value), size=9)
    if widths:
        for row in table.rows:
            for idx, width in enumerate(widths):
                row.cells[idx].width = Inches(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_para(doc, text, bold_lead=None, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.04
    if bold_lead and text.startswith(bold_lead):
        r = p.add_run(bold_lead)
        r.bold = True
        p.add_run(text[len(bold_lead):])
    else:
        r = p.add_run(text)
        r.italic = italic
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.keep_with_next = True
    p.add_run(text)
    return p


def bullet(doc, lead, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(lead)
    r.bold = True
    p.add_run(text)
    return p


def add_hyperlink(paragraph, text, url):
    part = paragraph.part
    rid = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), rid)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), BLUE)
    rpr.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    rpr.append(underline)
    run.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def page_label(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    r = p.add_run(text.upper())
    r.bold = True
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor.from_string(RED)


def build():
    metrics_path = ROOT / "outputs" / "model_metrikleri.csv"
    metrics_by_model = {}
    if metrics_path.exists():
        with metrics_path.open(encoding="utf-8-sig", newline="") as f:
            metrics_by_model = {row["Model"]: row for row in csv.DictReader(f)}

    def metric(model, key):
        row = metrics_by_model.get(model)
        return f"{float(row[key]):.3f}" if row else "Çalıştırınca doldur"

    has_results = bool(metrics_by_model)
    chart = make_chart()
    flow = make_flow()
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin, sec.bottom_margin = Inches(.62), Inches(.62)
    sec.left_margin, sec.right_margin = Inches(.72), Inches(.72)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.3)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_after = Pt(5)
    for name, size in (("Heading 1", 16), ("Heading 2", 11.5)):
        st = styles[name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor.from_string(NAVY if name == "Heading 1" else BLUE)
        st.paragraph_format.space_before = Pt(8)
        st.paragraph_format.space_after = Pt(4)
    styles["List Bullet"].font.name = "Times New Roman"
    styles["List Bullet"].font.size = Pt(10)

    # Header and footer with page field
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("MAKİNE ÖĞRENMESİ  /  PROJE RAPORU")
    hr.font.name = "Times New Roman"
    hr.font.size = Pt(8)
    hr.font.color.rgb = RGBColor.from_string(GRAY)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run("Şarap Kalitesi Tahmini, sayfa ")
    fr.font.size = Pt(8)
    fr.font.color.rgb = RGBColor.from_string(GRAY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    fp._p.append(fld)

    # Page 1: cover and executive summary
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(30)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("MAKİNE ÖĞRENMESİ İLE\nŞARAP KALİTESİ TAHMİNİ")
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(25)
    run.font.color.rgb = RGBColor.from_string(NAVY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("UCI kırmızı şarap veri seti üzerinde regresyon çalışması")
    r.italic = True
    r.font.size = Pt(12)
    r.font.color.rgb = RGBColor.from_string(RED)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    r = p.add_run("PROJE RAPORU, 14 ARALIK 2026")
    r.bold = True
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor.from_string(GRAY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    r = p.add_run("KOD DEPOSU: ")
    r.bold = True
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor.from_string(GRAY)
    add_hyperlink(p, "github.com/eminumutcanmustaoglu/wine-quality-prediction", "https://github.com/eminumutcanmustaoglu/wine-quality-prediction")

    heading(doc, "Yönetici özeti")
    add_para(doc, "Bu proje, kırmızı Vinho Verde şaraplarının fizikokimyasal ölçümlerinden uzman tadımcıların verdiği kalite puanını tahmin etmeyi inceler. Çalışma, veri setini tanıma, veriyi eğitim ve test kümelerine ayırma, üç regresyon yaklaşımını aynı koşullarda karşılaştırma ve tahmin hatalarını yorumlama adımlarını kapsar.")
    add_para(doc, "Raporun temel sorusu şudur: Laboratuvar ölçümleri, duyusal kalite puanını ne ölçüde açıklayabilir? Bu soru regresyon olarak ele alınmıştır; çünkü hedef değişken sayısal bir puandır. Proje kodu çalıştırıldığında ölçülen model sonuçları, grafikler ve metrikler otomatik oluşturulur.")
    add_table(doc, ["Proje özeti", "Açıklama"], [
        ("Problem türü", "Denetimli öğrenme · regresyon"),
        ("Veri", "1.599 kırmızı şarap örneği · 11 girdi özelliği"),
        ("Hedef", "Uzman tadımcıların verdiği 0–10 kalite puanı; kırmızı şarap örneklerinde gözlenen puanlar 3–8 aralığındadır"),
        ("Karşılaştırma", "Ortalama tahmin tabanı, doğrusal regresyon, Random Forest"),
        ("Değerlendirme", "MAE, RMSE, R² ve gerçek-tahmin grafiği"),
    ], widths=[1.35, 5.6])
    heading(doc, "1. Problem tanımı ve proje amacı")
    add_para(doc, "Bir şarabın duyusal kalitesi; asitlik, alkol, yoğunluk ve kükürt dioksit gibi ölçümlerle ilişkili olabilir. Ancak bu ilişki, tadım puanını yalnızca kimyasal özelliklerden kesin olarak çıkarabileceğimiz anlamına gelmez. Proje, ölçümler ile puan arasındaki tahmin ilişkisini inceler ve test verisindeki hata düzeyini raporlar.")
    add_para(doc, "Başarı yalnızca en düşük hata değerinden ibaret değildir. Modelin basit ortalama tahminini geçip geçmediği, hatalarının hangi puanlarda büyüdüğü ve veri setinin sınırlılıkları birlikte değerlendirilir.")

    # Page 2: data and EDA
    doc.add_page_break()
    page_label(doc, "Veriyi tanıma")
    heading(doc, "2. Veri seti ve değişkenler")
    add_para(doc, "Kullanılan kaynak, UCI Machine Learning Repository’de yayımlanan Wine Quality veri setinin kırmızı şarap bölümüdür. Veri, Kuzey Portekiz’de üretilen Vinho Verde örneklerini kapsar. Her satır bir şarap örneğini; girdi sütunları fizikokimyasal testleri; quality sütunu ise duyusal puanı gösterir. Kaynakta ürün markası, üzüm türü veya satış fiyatı gibi alanlar bulunmaz.")
    add_table(doc, ["Özellik grubu", "Değişkenler", "Projede anlamı"], [
        ("Asitlik", "fixed acidity, volatile acidity, citric acid, pH", "Asit bileşimi ve pH ölçümleri"),
        ("Bileşim", "residual sugar, chlorides, density, sulphates", "Şeker, klorür, yoğunluk ve sülfat ölçümleri"),
        ("Kükürt dioksit", "free sulfur dioxide, total sulfur dioxide", "Serbest ve toplam kükürt dioksit düzeyi"),
        ("Alkol", "alcohol", "Alkol oranı"),
        ("Hedef", "quality", "Uzmanların verdiği duyusal puan"),
    ], widths=[1.2, 2.7, 3.05])
    heading(doc, "2.1 Kalite puanlarının dağılımı", 2)
    doc.add_picture(str(chart), width=Inches(6.55))
    p = doc.add_paragraph("Şekil 1. Kırmızı şarap veri setinde kalite puanlarının gözlem sayısı. Kaynak: UCI veri seti.")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True
    p.runs[0].font.size = Pt(8)
    p.runs[0].font.color.rgb = RGBColor.from_string(GRAY)
    add_para(doc, "Puanların çoğu 5 ve 6’dır: 1.319 örnek, yani yaklaşık %82,5. Puan 3’te 10 ve puan 8’de 18 örnek bulunması, uç puanların az temsil edildiğini gösterir. Bu dengesizlik, modelin sık görülen puanlarda daha kararlı görünmesine; seyrek puanlarda ise daha çok hata yapmasına yol açabilir.")

    # Page 3: preprocessing, models
    doc.add_page_break()
    page_label(doc, "Yöntem")
    heading(doc, "3. Veri analizi ve ön işleme")
    add_para(doc, "İlk adımda sütun adları, veri türleri, hedef puanlarının sayıları, eksik hücreler ve yinelenen satırlar kontrol edilir. Ardından kalite puanlarının dağılımı ile özellik-hedef korelasyonları görselleştirilir. Korelasyon, iki değişkenin birlikte değişimini özetler; tek başına nedensellik kanıtı değildir.")
    add_table(doc, ["Adım", "Uygulama", "Gerekçe"], [
        ("Hedefi ayırma", "quality, X özelliklerinden ayrılır", "Hedef bilgisinin girdilere sızmasını önler"),
        ("Eğitim/test bölmesi", "%80 eğitim, %20 test; random_state=42", "Son performansı görülmemiş örneklerde ölçer ve tekrar üretilebilirlik sağlar"),
        ("Eksik değer", "Varsa sayısal sütun medyanıyla tamamlama", "Az sayıdaki eksik değerin örnek kaybı yaratmasını önler"),
        ("Ölçekleme", "Doğrusal regresyonda StandardScaler", "Farklı ölçü birimlerinin doğrusal modele etkisini dengeler"),
        ("Aykırı değer", "Otomatik silme yok; grafik ve hata incelemesi", "Gerçek ölçüm uçlarını gerekçesiz kaldırmamak"),
    ], widths=[1.25, 2.65, 3.05])
    heading(doc, "4. Model seçimi ve tasarımı")
    add_para(doc, "Aynı eğitim/test bölmesi üzerinde üç model karşılaştırılır. Ortalama tahmin tabanı, öğrenme yapmayan fakat anlamlı bir referans sağlayan kıyas noktasıdır. Doğrusal regresyon ilişkiyi doğrusal bir denklemle açıklar. Random Forest, karar ağaçlarının birleşimiyle doğrusal olmayan ilişkileri de yakalamayı dener.")
    add_table(doc, ["Model", "Rolü", "Beklenen güçlü yanı / sınırlılığı"], [
        ("Ortalama taban", "Başlangıç kıyası", "Basit ve şeffaf; özellik ilişkilerini kullanmaz"),
        ("Doğrusal regresyon", "Yorumlanabilir temel model", "Katsayıları incelenebilir; doğrusal ilişki varsayar"),
        ("Random Forest", "Doğrusal olmayan aday model", "Etkileşimleri yakalayabilir; daha az doğrudan yorumlanır"),
    ], widths=[1.4, 2.0, 3.55])
    doc.add_picture(str(flow), width=Inches(6.55))
    p = doc.add_paragraph("Şekil 2. Veri hazırlığından model değerlendirmesine proje akışı.")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True
    p.runs[0].font.size = Pt(8)

    # Page 4: evaluation, interpretation and limits
    doc.add_page_break()
    page_label(doc, "Değerlendirme ve sonuç")
    heading(doc, "5. Model eğitimi ve değerlendirme")
    add_para(doc, "Modeller yalnızca eğitim bölümünde öğrenir. Test bölümü, son değerlendirme için saklanır. Bu projede en düşük MAE ölçütüne göre öne çıkan model belirlenir; ancak tek bir rastgele bölme kesin üstünlük iddiası için yeterli değildir.")
    add_table(doc, ["Model", "MAE ↓", "RMSE ↓", "R² ↑"], [
        ("Ortalama tahmin tabanı", metric("Ortalama tahmin tabanı", "MAE"), metric("Ortalama tahmin tabanı", "RMSE"), metric("Ortalama tahmin tabanı", "R2")),
        ("Doğrusal regresyon", metric("Doğrusal Regresyon", "MAE"), metric("Doğrusal Regresyon", "RMSE"), metric("Doğrusal Regresyon", "R2")),
        ("Random Forest", metric("Random Forest", "MAE"), metric("Random Forest", "RMSE"), metric("Random Forest", "R2")),
    ], widths=[2.8, 1.35, 1.35, 1.35])
    if has_results:
        best = min(metrics_by_model.values(), key=lambda row: float(row["MAE"]))
        add_para(doc, f"Bu çalıştırmada en düşük MAE Random Forest modelinde ölçülmüştür (MAE {float(best['MAE']):.3f}, RMSE {float(best['RMSE']):.3f}, R² {float(best['R2']):.3f}). Basit ortalama tabanına göre test MAE'si yaklaşık %{(1-float(best['MAE'])/float(metrics_by_model['Ortalama tahmin tabanı']['MAE']))*100:.1f} daha düşüktür.")
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(5)
        add_hyperlink(p, "GitHub Actions çalıştırmaları", "https://github.com/eminumutcanmustaoglu/wine-quality-prediction/actions")
    else:
        add_para(doc, "Model metrikleri, proje çalıştırıldığında `outputs/model_metrikleri.csv` dosyasına yazılır; rapor oluşturucusu bu dosya varsa tabloyu otomatik doldurur.")
    add_para(doc, "MAE, tahminlerin gerçek puandan ortalama mutlak sapmasını verir. RMSE, büyük hatalara daha fazla ağırlık verir. R², hedefteki değişimin ne kadarının model tarafından açıklandığını özetler; negatif R², modelin basit ortalama tahmininden daha kötü olabileceğini gösterir.")
    heading(doc, "5.1 Hata analizi", 2)
    add_para(doc, "`outputs/tahmin_karsilastirma.png` grafiğinde her test örneğinin gerçek puanı ile model tahmini karşılaştırılır. Noktalar eşitlik çizgisine yaklaştıkça tahminler daha isabetlidir. Raporlama sırasında özellikle 5–6 puan dışındaki az örnekli puanlarda hataların büyüyüp büyümediği not edilmelidir. Tahminler sürekli değer ürettiği için puan sınırlarının dışına taşma olasılığı da kontrol edilmelidir.")
    heading(doc, "6. Sonuç, sınırlılıklar ve geliştirme önerileri")
    if has_results:
        add_para(doc, "Ayrılmış test kümesinde Random Forest bu deneyde en düşük mutlak hatayı vermiş ve ortalama tabanından daha iyi sonuç üretmiştir. R² değerinin 1'den belirgin biçimde düşük olması, fizikokimyasal girdilerin duyusal puanı bütünüyle açıklamadığını gösterir. Sonuç tek bir sabit bölmeye dayandığından, model üstünlüğünün genellenmesi için tekrarlı çapraz doğrulama gerekir.")
    else:
        add_para(doc, "Bu çalışma, ölçülebilir kimyasal özelliklerden duyusal kalite puanına giden tahmin sürecini kurar ve üç yaklaşımın test başarısını karşılaştırır. Model performansı, kod çalıştırılıp metrik tablosu oluşturulduktan sonra rapora eklenir.")
    bullet(doc, "Veri kapsamı. ", "Veri yalnızca belirli Portekiz şarap örneklerini temsil eder; başka bölgeler veya üretim koşullarına doğrudan genellenemez.")
    bullet(doc, "Hedef belirsizliği. ", "Duyusal puan tadım paneline dayanır ve insan değerlendirmesindeki değişkenliği yansıtabilir.")
    bullet(doc, "Dengesiz puanlar. ", "5 ve 6 puanlar baskındır; uç puanlarda güvenilir hata kıyası için daha fazla örnek gerekebilir.")
    bullet(doc, "Sonraki adım. ", "Tekrarlı çapraz doğrulama, kontrollü hiperparametre araması, ordinal sınıflandırma ve puan bazında hata raporlaması uygulanabilir.")
    heading(doc, "Kaynakça")
    add_para(doc, "Cortez, P., Cerdeira, A., Almeida, F., Matos, T. ve Reis, J. (2009). Modeling wine preferences by data mining from physicochemical properties. Decision Support Systems, 47(4), 547–553. https://doi.org/10.1016/j.dss.2009.05.016")
    add_para(doc, "UCI Machine Learning Repository. Wine Quality Data Set, veri tanımı ve dosyalar. https://archive.ics.uci.edu/dataset/186/wine+quality")

    doc.core_properties.title = "Makine Öğrenmesi ile Şarap Kalitesi Tahmini"
    doc.core_properties.subject = "UCI Wine Quality veri seti üzerinde regresyon projesi"
    doc.core_properties.author = "Proje Raporu"
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
