import os
import io
import itertools
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
import streamlit as st

from analyze_besiktas import compute_team_stats, RIVALS

st.set_page_config(page_title="Beşiktaş JK - Karar Destek Paneli", layout="wide")

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "outputs")

df_2526 = pd.read_csv(os.path.join(DATA_DIR, "superlig_2526.csv"))
df_2627 = pd.read_csv(os.path.join(DATA_DIR, "superlig_2627.csv"))

st.title("Beşiktaş JK — Kadro & Transfer Karar Destek Paneli")
st.caption("Süper Lig 2025-26 & 2026-27 gerçek maç verileriyle darboğaz analizi, rakip kıyaslaması ve kısıtlar altında transfer optimizasyonu.")

# --- 1. ÖZET METRİKLER ---
bjk_25 = compute_team_stats(df_2526, "Besiktas")
bjk_26 = compute_team_stats(df_2627, "Besiktas")

col1, col2, col3, col4 = st.columns(4)
col1.metric("2026-27 Maç Başı Puan (PPG)", f"{bjk_26['PPG']:.2f}", f"{bjk_26['PPG'] - bjk_25['PPG']:+.2f} vs 25-26")
col2.metric("İç Saha PPG", f"{bjk_26['Home_PPG']:.2f}", f"{bjk_26['Home_PPG'] - bjk_25['Home_PPG']:+.2f}")
col3.metric("Deplasman PPG (Darboğaz)", f"{bjk_26['Away_PPG']:.2f}", f"{bjk_26['Away_PPG'] - bjk_25['Away_PPG']:+.2f}", delta_color="inverse")
col4.metric("Şut-Gol Dönüşümü", f"%{bjk_26['Goal_Conv_%']:.1f}", f"{bjk_26['Goal_Conv_%'] - bjk_25['Goal_Conv_%']:+.1f}%")

st.divider()

# --- 2. GRAFİKLER ---
tab1, tab2, tab3 = st.tabs(["Rakip Kıyaslaması (2026-27)", "İç Saha / Deplasman Darboğazı", "Transfer Matrisi & Optimizasyon"])

with tab1:
    st.subheader("Süper Lig Zirve Yarışı Kıyaslaması")
    rivals_df = pd.DataFrame([compute_team_stats(df_2627, t) for t in RIVALS]).sort_values("PPG", ascending=False)
    st.dataframe(rivals_df, use_container_width=True, hide_index=True)
    st.image(os.path.join(OUT_DIR, "besiktas_vs_rivals_2627.png"), use_container_width=True)

with tab2:
    st.subheader("Beşiktaş Sezonlar Arası İç Saha / Deplasman Dengesi")
    st.info("**Teşhis:** İç sahada `2.71 PPG` ile ligin en iyilerinden biri olunmasına rağmen deplasmanda `1.17 PPG`'ye düşülmesi ve rakip isabetli şutlarının `%29.4`'ünün gol olması ana darboğazdır.")
    st.image(os.path.join(OUT_DIR, "besiktas_home_away_bottleneck.png"), use_container_width=True)

with tab3:
    st.subheader("Yaş & Maliyet Segmentli Transfer Karar Matrisi")

    st.markdown("#### Sat-Al Simülatörü (Ayrılacak Oyuncular)")
    s1, s2, s3 = st.columns(3)
    sell_rashica = s1.checkbox("Milot Rashica (+€4.0M | +1 Yabancı)")
    sell_djalo = s2.checkbox("Tiago Djaló (+€3.5M | +1 Yabancı)")
    sell_cerny = s3.checkbox("Václav Černý (+€4.5M | +1 Yabancı)")

    extra_budget = (4.0 if sell_rashica else 0.0) + (3.5 if sell_djalo else 0.0) + (4.5 if sell_cerny else 0.0)
    extra_foreign = (1 if sell_rashica else 0) + (1 if sell_djalo else 0) + (1 if sell_cerny else 0)

    if "budget_slider" not in st.session_state:
        st.session_state["budget_slider"] = 15.0
        st.session_state["prev_extra_budget"] = 0.0
    if "foreign_slider" not in st.session_state:
        st.session_state["foreign_slider"] = 2
        st.session_state["prev_extra_foreign"] = 0

    max_b = 25.0 + extra_budget
    max_f = 4 + extra_foreign
    st.session_state["budget_slider"] = min(max_b, max(5.0, st.session_state["budget_slider"] + (extra_budget - st.session_state["prev_extra_budget"])))
    st.session_state["prev_extra_budget"] = extra_budget
    st.session_state["foreign_slider"] = min(max_f, max(0, st.session_state["foreign_slider"] + (extra_foreign - st.session_state["prev_extra_foreign"])))
    st.session_state["prev_extra_foreign"] = extra_foreign

    c1, c2, c3, c4, c5 = st.columns(5)
    budget = c1.slider("Bonservis Bütçesi (€M)", 5.0, max_b, key="budget_slider", step=0.5)
    max_wage = c2.slider("Yıllık Maaş Tavanı (€M)", 2.0, 15.0, 8.5, 0.5)
    max_foreign = c3.slider("Yabancı Kontenjanı", 0, max_f, key="foreign_slider", step=1)
    age_filter = c4.multiselect("Yaş Segmenti", ["Genç (<=23)", "Orta Yaş (24-27)", "Tecrübeli (28+)"], default=["Genç (<=23)", "Orta Yaş (24-27)", "Tecrübeli (28+)"])
    pos_groups = ["Sağ Kanat", "Stoper", "Orta Saha", "Bek", "Santrfor"]
    pos_filter = c5.multiselect("Mevki Filtresi", pos_groups, default=pos_groups)

    with st.expander("Etki Skoru & Maaş Skalası Nasıl Hesaplanıyor?"):
        st.markdown("""
        **1. Etki Skoru (0–10):** 4 ana parametrenin ağırlıklı ortalamasıdır:
        * **Taktik & Sistem Uyumu (%35):** Önde baskı, topa sahip olma ve pozisyon içi rol uyumu.
        * **Darboğaz Çözüm Gücü (%30):** Beşiktaş'ın deplasman/savunma/bitiricilik açıklarını doğrudan kapatma potansiyeli.
        * **Fiziksel & Tempo Hazırlığı (%20):** Maç temposu, sakatlık geçmişi ve lig seviyesine adaptasyon.
        * **Maliyet / Yaş Verimliliği (%15):** Bonservis + maaş yüküne göre yeniden satış veya uzun vadeli katkı potansiyeli.

        **2. Süper Lig Maaş Çarpanı (Türkiye Primi):**
        Büyük 5 ligden (Premier Lig, Serie A, Bundesliga vb.) Türkiye'ye gelen oyuncular, Avrupa'daki **net** maaşlarının ortalama **1.40x – 1.45x** katı net ücret talep etmektedir (ör. Joe Willock: İngiltere net ~€2.75M × 1.45 ≈ **€4.0M/yıl net**).
        """)

    candidates = [
        # Sağ Kanat / Hücum
        {"Oyuncu": "Edon Zhegrova (Juventus)", "Mevki": "Sağ Kanat", "Yaş": "27 (Orta Yaş)", "Kalan Sözleşme": "3.5 Yıl (2030)", "Maliyet (€M)": 5.0, "Maaş (€M/yıl)": 3.6, "Yabancı": 1, "Taktik": 9.3, "Darboğaz": 9.2, "Tempo": 8.6, "Verim": 9.0, "Etki": 9.1, "Oyuna Uyum": "Yüksek (9.2/10)", "Kadroya Katkısı": "Birebirde adam eksiltme ve direkt skor"},
        {"Oyuncu": "Dodi Lukebakio (Benfica)", "Mevki": "Sağ Kanat", "Yaş": "29 (Tecrübeli)", "Kalan Sözleşme": "3.5 Yıl (2030)", "Maliyet (€M)": 9.5, "Maaş (€M/yıl)": 3.8, "Yabancı": 1, "Taktik": 8.5, "Darboğaz": 8.6, "Tempo": 8.4, "Verim": 7.6, "Etki": 8.4, "Oyuna Uyum": "Yüksek (8.5/10)", "Kadroya Katkısı": "Ceza sahası bitiriciliği ve tecrübe"},
        {"Oyuncu": "Fares Ghedjemis (Frosinone)", "Mevki": "Sağ Kanat", "Yaş": "23 (Genç)", "Kalan Sözleşme": "1.5 Yıl (2028)", "Maliyet (€M)": 3.0, "Maaş (€M/yıl)": 1.4, "Yabancı": 1, "Taktik": 8.0, "Darboğaz": 6.8, "Tempo": 7.0, "Verim": 7.5, "Etki": 7.3, "Oyuna Uyum": "İyi (8.0/10)", "Kadroya Katkısı": "Düşük maliyetli hız ve geçiş tehdidi"},
        {"Oyuncu": "Eren Dinkçi (Werder Bremen)", "Mevki": "Sağ Kanat", "Yaş": "25 (Orta Yaş)", "Kalan Sözleşme": "1.5 Yıl (2028)", "Maliyet (€M)": 6.0, "Maaş (€M/yıl)": 2.2, "Yabancı": 0, "Taktik": 8.5, "Darboğaz": 8.0, "Tempo": 8.2, "Verim": 8.1, "Etki": 8.2, "Oyuna Uyum": "Yüksek (8.5/10)", "Kadroya Katkısı": "Yerli statüsünde patlayıcı hız ve pres"},
        {"Oyuncu": "Yusuf Sarı (Başakşehir)", "Mevki": "Sağ Kanat", "Yaş": "28 (Tecrübeli)", "Kalan Sözleşme": "1.5 Yıl (2028)", "Maliyet (€M)": 3.5, "Maaş (€M/yıl)": 1.6, "Yabancı": 0, "Taktik": 8.1, "Darboğaz": 7.4, "Tempo": 7.5, "Verim": 7.6, "Etki": 7.7, "Oyuna Uyum": "İyi (8.1/10)", "Kadroya Katkısı": "Lig içi hazır yerli dripling ve orta tehdidi"},
        {"Oyuncu": "Koji Miyoshi (Bochum)", "Mevki": "Sağ Kanat/10", "Yaş": "29 (Tecrübeli)", "Kalan Sözleşme": "1.5 Yıl (2028)", "Maliyet (€M)": 2.5, "Maaş (€M/yıl)": 1.3, "Yabancı": 1, "Taktik": 8.2, "Darboğaz": 7.1, "Tempo": 7.4, "Verim": 7.5, "Etki": 7.6, "Oyuna Uyum": "İyi (8.2/10)", "Kadroya Katkısı": "Düşük maliyetli dar alan tekniği ve pres"},

        # Stoper
        {"Oyuncu": "Martin Vitik (Bologna)", "Mevki": "Sağ Stoper", "Yaş": "23 (Genç)", "Kalan Sözleşme": "2.5 Yıl (2029)", "Maliyet (€M)": 9.0, "Maaş (€M/yıl)": 2.6, "Yabancı": 1, "Taktik": 9.4, "Darboğaz": 8.9, "Tempo": 8.2, "Verim": 8.2, "Etki": 8.8, "Oyuna Uyum": "Mükemmel (9.4/10)", "Kadroya Katkısı": "Önde baskıda hızlı kademe ve oyun kurulumu"},
        {"Oyuncu": "Caleb Okoli (Leicester)", "Mevki": "Sağ Stoper", "Yaş": "25 (Orta Yaş)", "Kalan Sözleşme": "2.5 Yıl (2029)", "Maliyet (€M)": 8.0, "Maaş (€M/yıl)": 2.8, "Yabancı": 1, "Taktik": 8.4, "Darboğaz": 8.3, "Tempo": 8.1, "Verim": 7.9, "Etki": 8.2, "Oyuna Uyum": "Yüksek (8.4/10)", "Kadroya Katkısı": "Fiziksel ikili mücadele ve açık alan savunması"},
        {"Oyuncu": "Taha Altıkardeş (Göztepe)", "Mevki": "Stoper", "Yaş": "23 (Genç)", "Kalan Sözleşme": "1.5 Yıl (2028)", "Maliyet (€M)": 3.5, "Maaş (€M/yıl)": 1.0, "Yabancı": 0, "Taktik": 7.9, "Darboğaz": 6.6, "Tempo": 6.8, "Verim": 7.0, "Etki": 7.1, "Oyuna Uyum": "İyi (7.9/10)", "Kadroya Katkısı": "Yerli genç stoper derinliği ve atletizm"},
        {"Oyuncu": "Merih Demiral (Al-Ahli)", "Mevki": "Stoper", "Yaş": "28 (Tecrübeli)", "Kalan Sözleşme": "6 Ay (Haz 2027)", "Maliyet (€M)": 8.0, "Maaş (€M/yıl)": 4.8, "Yabancı": 0, "Taktik": 7.5, "Darboğaz": 8.8, "Tempo": 8.5, "Verim": 8.6, "Etki": 8.3, "Oyuna Uyum": "Orta (7.5/10)", "Kadroya Katkısı": "Ceza sahası savunması ve liderlik"},

        # Merkez Orta Saha / 6-8 Numara
        {"Oyuncu": "Nicolas Raskin (Rangers)", "Mevki": "Merkez/8 No", "Yaş": "25 (Orta Yaş)", "Kalan Sözleşme": "1.5 Yıl (2028)", "Maliyet (€M)": 7.0, "Maaş (€M/yıl)": 2.8, "Yabancı": 1, "Taktik": 8.9, "Darboğaz": 8.6, "Tempo": 8.1, "Verim": 8.0, "Etki": 8.5, "Oyuna Uyum": "Yüksek (8.9/10)", "Kadroya Katkısı": "Deplasmanda orta saha direnci ve pres"},
        {"Oyuncu": "Joe Willock (Newcastle)", "Mevki": "Box-to-Box", "Yaş": "27 (Orta Yaş)", "Kalan Sözleşme": "6 Ay (Haz 2027)", "Maliyet (€M)": 10.0, "Maaş (€M/yıl)": 4.0, "Yabancı": 1, "Taktik": 8.7, "Darboğaz": 8.8, "Tempo": 8.4, "Verim": 8.3, "Etki": 8.6, "Oyuna Uyum": "Yüksek (8.7/10)", "Kadroya Katkısı": "Top taşıma ve ceza sahasına sürpriz koşu"},
        {"Oyuncu": "Maestro (Alanyaspor)", "Mevki": "6/8 No", "Yaş": "23 (Genç)", "Kalan Sözleşme": "2.5 Yıl (2029)", "Maliyet (€M)": 2.5, "Maaş (€M/yıl)": 0.9, "Yabancı": 1, "Taktik": 8.0, "Darboğaz": 6.7, "Tempo": 6.9, "Verim": 7.0, "Etki": 7.2, "Oyuna Uyum": "İyi (8.0/10)", "Kadroya Katkısı": "Lig içi düşük maliyetli dinamizm"},
        {"Oyuncu": "Berkay Özcan (Başakşehir)", "Mevki": "8/10 No", "Yaş": "28 (Tecrübeli)", "Kalan Sözleşme": "1.5 Yıl (2028)", "Maliyet (€M)": 3.0, "Maaş (€M/yıl)": 1.5, "Yabancı": 0, "Taktik": 7.8, "Darboğaz": 6.5, "Tempo": 6.6, "Verim": 6.8, "Etki": 7.0, "Oyuna Uyum": "İyi (7.8/10)", "Kadroya Katkısı": "Yerli pas kalitesi ve rotasyon"},
        {"Oyuncu": "Emirhan İlkhan (Torino)", "Mevki": "Merkez/8 No", "Yaş": "22 (Genç)", "Kalan Sözleşme": "6 Ay (Haz 2027)", "Maliyet (€M)": 3.5, "Maaş (€M/yıl)": 1.4, "Yabancı": 0, "Taktik": 8.3, "Darboğaz": 7.2, "Tempo": 7.3, "Verim": 8.2, "Etki": 7.7, "Oyuna Uyum": "Yüksek (8.3/10)", "Kadroya Katkısı": "Yerli genç dinamizm, top taşıma ve pres"},
        {"Oyuncu": "İsak Vural (Pisa)", "Mevki": "8/10 No", "Yaş": "20 (Genç)", "Kalan Sözleşme": "2.5 Yıl (2029)", "Maliyet (€M)": 3.0, "Maaş (€M/yıl)": 0.9, "Yabancı": 0, "Taktik": 8.0, "Darboğaz": 6.9, "Tempo": 7.0, "Verim": 8.4, "Etki": 7.5, "Oyuna Uyum": "İyi (8.0/10)", "Kadroya Katkısı": "Yerli yüksek potansiyel, teknik ve dikine pas"},

        # Bekler
        {"Oyuncu": "Zeki Çelik (Juventus)", "Mevki": "Sağ Bek", "Yaş": "29 (Tecrübeli)", "Kalan Sözleşme": "2.5 Yıl (2029)", "Maliyet (€M)": 8.5, "Maaş (€M/yıl)": 3.4, "Yabancı": 0, "Taktik": 8.6, "Darboğaz": 8.1, "Tempo": 8.0, "Verim": 7.8, "Etki": 8.2, "Oyuna Uyum": "Yüksek (8.6/10)", "Kadroya Katkısı": "Yerli sağ bek, savunma disiplini"},

        # Forvet
        {"Oyuncu": "Rômulo (RB Leipzig)", "Mevki": "Santrfor", "Yaş": "24 (Orta Yaş)", "Kalan Sözleşme": "3.5 Yıl (2030)", "Maliyet (€M)": 12.0, "Maaş (€M/yıl)": 3.5, "Yabancı": 1, "Taktik": 8.6, "Darboğaz": 8.2, "Tempo": 8.0, "Verim": 7.8, "Etki": 8.2, "Oyuna Uyum": "Yüksek (8.6/10)", "Kadroya Katkısı": "Fizik güç, bağlantı oyunu ve bitiricilik"},
        {"Oyuncu": "Bertuğ Yıldırım (Başakşehir)", "Mevki": "Santrfor", "Yaş": "24 (Orta Yaş)", "Kalan Sözleşme": "2.5 Yıl (2029)", "Maliyet (€M)": 4.0, "Maaş (€M/yıl)": 1.3, "Yabancı": 0, "Taktik": 7.9, "Darboğaz": 7.0, "Tempo": 7.1, "Verim": 7.0, "Etki": 7.3, "Oyuna Uyum": "İyi (7.9/10)", "Kadroya Katkısı": "Yerli santrfor, hava topu"},
        {"Oyuncu": "Tiago Tomás (Stuttgart)", "Mevki": "Santrfor/Kanat", "Yaş": "24 (Orta Yaş)", "Kalan Sözleşme": "1.5 Yıl (2028)", "Maliyet (€M)": 7.5, "Maaş (€M/yıl)": 2.5, "Yabancı": 1, "Taktik": 8.5, "Darboğaz": 8.1, "Tempo": 8.3, "Verim": 8.0, "Etki": 8.3, "Oyuna Uyum": "Yüksek (8.5/10)", "Kadroya Katkısı": "Önde pres başlatan hareketli forvet"},
    ]

    def matches_age(age_str: str) -> bool:
        return any(seg.split(" ")[0] in age_str for seg in age_filter)

    def matches_pos(pos_str: str) -> bool:
        mapping = {
            "Sağ Kanat": ["Sağ Kanat"],
            "Stoper": ["Stoper"],
            "Orta Saha": ["Merkez", "Box-to-Box", "6/8 No", "8/10 No"],
            "Bek": ["Bek"],
            "Santrfor": ["Santrfor"],
        }
        return any(k in pos_str for g in pos_filter for k in mapping.get(g, []))

    display_cols = ["Oyuncu", "Mevki", "Yaş", "Kalan Sözleşme", "Maliyet (€M)", "Maaş (€M/yıl)", "Yabancı", "Etki", "Oyuna Uyum", "Kadroya Katkısı"]

    filtered = [c for c in candidates if matches_age(c["Yaş"]) and matches_pos(c["Mevki"])]
    best_combo, best_impact = [], -1.0
    for r in range(1, min(3, len(filtered)) + 1):
        for combo in itertools.combinations(filtered, r):
            if (
                sum(c["Maliyet (€M)"] for c in combo) <= budget
                and sum(c["Maaş (€M/yıl)"] for c in combo) <= max_wage
                and sum(c["Yabancı"] for c in combo) <= max_foreign
            ):
                imp = sum(c["Etki"] for c in combo)
                if imp > best_impact:
                    best_impact = imp
                    best_combo = list(combo)

    st.markdown("#### Önerilen Optimal Transfer Paketi")
    if best_combo:
        tot_cost = sum(c["Maliyet (€M)"] for c in best_combo)
        tot_wage = sum(c["Maaş (€M/yıl)"] for c in best_combo)
        st.success(f"Bonservis: **€{tot_cost:.1f}M** | Yıllık Maaş: **€{tot_wage:.1f}M** | Toplam Etki Skoru: **{best_impact:.1f}**")
        st.dataframe(pd.DataFrame(best_combo)[display_cols], use_container_width=True, hide_index=True)
    else:
        st.warning("Seçilen kısıtlara uygun kombinasyon bulunamadı. Bütçeyi, maaş tavanını veya yabancı sınırını artırın.")

    # --- Manuel Oyuncu Seçimi + İlk 11 Saha Dizilişi (4-2-3-1) ---
    st.markdown("#### İlk 11 Saha Dizilişi Simülasyonu (4-2-3-1)")
    default_picks = [c["Oyuncu"] for c in best_combo]
    manual_picks = st.multiselect(
        "İlk 11'e eklenecek oyuncuları kendin seçebilir veya otomatik öneriyi kullanabilirsin:",
        [c["Oyuncu"] for c in candidates],
        default=default_picks,
    )
    active_combo = [c for c in candidates if c["Oyuncu"] in manual_picks]

    xi = {
        "KL": ("Alexander Nübel", 50, 8),
        "SĞB": ("Taylan Bulut", 82, 24),
        "SĞS": ("Tiago Djaló", 63, 22),
        "SLS": ("Emirhan Topçu", 37, 22),
        "SLB": ("Rıdvan Yılmaz", 18, 24),
        "DOS1": ("Salih Özcan", 38, 44),
        "DOS2": ("Junior Olaitan", 62, 44),
        "SĞK": ("Ernest Poku", 82, 66),
        "OOS": ("Orkun Kökçü", 50, 68),
        "SLK": ("Leandro Trossard", 18, 66),
        "ST": ("Dušan Vlahović", 50, 86),
    }
    for c in active_combo:
        name_short = c["Oyuncu"].split(" (")[0]
        if "Kanat" in c["Mevki"]:
            xi["SĞK"] = (f"★ {name_short}", 82, 66)
        elif "Stoper" in c["Mevki"]:
            xi["SĞS"] = (f"★ {name_short}", 63, 22)
        elif "No" in c["Mevki"] or "Box" in c["Mevki"]:
            xi["DOS2"] = (f"★ {name_short}", 62, 44)
        elif "Bek" in c["Mevki"]:
            xi["SĞB"] = (f"★ {name_short}", 82, 24)
        elif "Santrfor" in c["Mevki"]:
            xi["ST"] = (f"★ {name_short}", 50, 86)

    col_xi, col_rad = st.columns(2)

    with col_xi:
        pitch_fig, pitch_ax = plt.subplots(figsize=(6, 4.3))
        pitch_ax.set_facecolor("#1E5631")
        pitch_ax.add_patch(patches.Rectangle((0, 0), 100, 100, fill=False, edgecolor="white", linewidth=2))
        pitch_ax.axhline(50, color="white", linewidth=1.2)
        pitch_ax.set_xlim(0, 100)
        pitch_ax.set_ylim(0, 100)
        pitch_ax.set_xticks([])
        pitch_ax.set_yticks([])
        for role, (pname, px, py) in xi.items():
            is_new = pname.startswith("★")
            pitch_ax.scatter(px, py, s=190, color="#E30A17" if is_new else "#111111", edgecolors="white", zorder=3)
            pitch_ax.text(px, py - 5.5, pname, ha="center", va="top", color="white", fontsize=7.5, fontweight="bold" if is_new else "normal")
        pitch_ax.set_title("4-2-3-1 Öngörülen İlk 11 (Kırmızı = Seçilen)", color="black", fontweight="bold", fontsize=10.5)
        st.pyplot(pitch_fig)

    with col_rad:
        rc1, rc2 = st.columns(2)
        p_names = [c["Oyuncu"] for c in candidates]
        p1_name = rc1.selectbox("1. Oyuncu", p_names, index=0, key="radar_p1")
        p2_name = rc2.selectbox("2. Oyuncu", p_names, index=1, key="radar_p2")
        p1 = next(c for c in candidates if c["Oyuncu"] == p1_name)
        p2 = next(c for c in candidates if c["Oyuncu"] == p2_name)

        cats = ["Taktik", "Darboğaz", "Tempo", "Verim"]
        angles = [i * (2 * 3.14159265 / len(cats)) for i in range(len(cats))]
        angles += angles[:1]
        v1 = [p1[k] for k in cats] + [p1[cats[0]]]
        v2 = [p2[k] for k in cats] + [p2[cats[0]]]

        r_fig, r_ax = plt.subplots(figsize=(5.2, 4.0), subplot_kw=dict(polar=True))
        r_ax.plot(angles, v1, color="#E30A17", linewidth=2, label=p1_name.split(" (")[0])
        r_ax.fill(angles, v1, color="#E30A17", alpha=0.2)
        r_ax.plot(angles, v2, color="#111111", linewidth=2, label=p2_name.split(" (")[0])
        r_ax.fill(angles, v2, color="#111111", alpha=0.15)
        r_ax.set_xticks(angles[:-1])
        r_ax.set_xticklabels(cats, fontweight="bold", fontsize=9)
        r_ax.set_ylim(0, 10)
        r_ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.15), frameon=False, fontsize=8.5)
        st.pyplot(r_fig)
        plt.close(r_fig)

    # --- Beklenen Performans Projeksiyonu (xPPG) ---
    in_impact = sum(c["Etki"] for c in active_combo)
    out_drag = (1.5 if sell_rashica else 0.0) + (1.2 if sell_djalo else 0.0) + (1.4 if sell_cerny else 0.0)
    net_gain = max(0.0, in_impact - out_drag)
    proj_ppg = min(2.75, bjk_26["PPG"] + net_gain * 0.012)
    proj_away = min(2.40, bjk_26["Away_PPG"] + net_gain * 0.018)
    proj_gf = min(2.90, bjk_26["GF_pg"] + net_gain * 0.011)

    st.markdown("#### Transfer Sonrası Beklenen Performans Projeksiyonu")
    e1, e2, e3 = st.columns(3)
    e1.metric("Beklenen PPG", f"{proj_ppg:.2f}", f"{proj_ppg - bjk_26['PPG']:+.2f} vs mevcut")
    e2.metric("Beklenen Deplasman PPG", f"{proj_away:.2f}", f"{proj_away - bjk_26['Away_PPG']:+.2f} vs mevcut")
    e3.metric("Beklenen Gol / Maç", f"{proj_gf:.2f}", f"{proj_gf - bjk_26['GF_pg']:+.2f} vs mevcut")
    st.caption("Not: Seçilen gelen/giden oyuncuların Etki Skoruna dayalı simülasyon projeksiyonudur.")

    # --- Görselli PDF Raporu (2 Sayfa) ---
    if active_combo:
        pdf_buf = io.BytesIO()
        with PdfPages(pdf_buf) as pdf:
            # Sayfa 1: Özet + 4-2-3-1 Saha Dizilişi
            p_fig, (ax_txt, ax_pitch) = plt.subplots(2, 1, figsize=(8.27, 11.69), gridspec_kw={"height_ratios": [1, 1.4]})
            ax_txt.axis("off")
            a_cost = sum(c["Maliyet (€M)"] for c in active_combo)
            a_wage = sum(c["Maaş (€M/yıl)"] for c in active_combo)
            a_imp = sum(c["Etki"] for c in active_combo)
            lines = [
                "BEŞİKTAŞ JK — TRANSFER & KADRO KARAR DESTEK RAPORU",
                f"2026-27 Performans: {bjk_26['PPG']:.2f} PPG | İç Saha: {bjk_26['Home_PPG']:.2f} | Deplasman: {bjk_26['Away_PPG']:.2f}",
                f"Seçilen Paket: Bonservis €{a_cost:.1f}M | Maaş €{a_wage:.1f}M/yıl | Toplam Etki: {a_imp:.1f}",
                "",
            ]
            for c in active_combo:
                lines.append(f" • {c['Oyuncu']} ({c['Mevki']}, {c['Yaş']}) - €{c['Maliyet (€M)']}M + €{c['Maaş (€M/yıl)']}M/yıl | Etki: {c['Etki']}")
            ax_txt.text(0.02, 0.95, "\n".join(lines), va="top", ha="left", fontsize=9.5, family="sans-serif")

            ax_pitch.set_facecolor("#1E5631")
            ax_pitch.add_patch(patches.Rectangle((0, 0), 100, 100, fill=False, edgecolor="white", linewidth=2))
            ax_pitch.axhline(50, color="white", linewidth=1.2)
            ax_pitch.set_xlim(0, 100)
            ax_pitch.set_ylim(0, 100)
            ax_pitch.set_xticks([])
            ax_pitch.set_yticks([])
            for role, (pname, px, py) in xi.items():
                is_new = pname.startswith("★")
                ax_pitch.scatter(px, py, s=200, color="#E30A17" if is_new else "#111111", edgecolors="white", zorder=3)
                ax_pitch.text(px, py - 5.5, pname, ha="center", va="top", color="white", fontsize=8, fontweight="bold" if is_new else "normal")
            ax_pitch.set_title("4-2-3-1 Öngörülen İlk 11 (Kırmızı = Seçilen Transferler)", fontweight="bold")
            plt.tight_layout()
            pdf.savefig(p_fig)
            plt.close(p_fig)

            # Sayfa 2: Rakip Kıyaslaması & Darboğaz Grafikleri
            p2_fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.27, 11.69))
            ax1.imshow(plt.imread(os.path.join(OUT_DIR, "besiktas_vs_rivals_2627.png")))
            ax1.axis("off")
            ax2.imshow(plt.imread(os.path.join(OUT_DIR, "besiktas_home_away_bottleneck.png")))
            ax2.axis("off")
            plt.tight_layout()
            pdf.savefig(p2_fig)
            plt.close(p2_fig)

        st.download_button("Görselli Yönetici Özeti PDF İndir", data=pdf_buf.getvalue(), file_name="besiktas_transfer_raporu.pdf", mime="application/pdf")
    plt.close(pitch_fig)

    # --- Senaryo Kıyaslama Modu ---
    st.markdown("#### Senaryo Kıyaslaması: Genç & Gelecek vs Hazır Yıldız")
    sc1, sc2 = st.columns(2)
    young_pool = [c for c in candidates if "Genç" in c["Yaş"]]
    vet_pool = [c for c in candidates if "Tecrübeli" in c["Yaş"] or "Orta Yaş" in c["Yaş"]]
    sc1.info(f"**Senaryo A (Genç <=23):** {len(young_pool)} aday | Ort. Maliyet: €{sum(c['Maliyet (€M)'] for c in young_pool)/max(len(young_pool),1):.1f}M | Ort. Etki: {sum(c['Etki'] for c in young_pool)/max(len(young_pool),1):.1f}")
    sc2.info(f"**Senaryo B (Hazır 24+):** {len(vet_pool)} aday | Ort. Maliyet: €{sum(c['Maliyet (€M)'] for c in vet_pool)/max(len(vet_pool),1):.1f}M | Ort. Etki: {sum(c['Etki'] for c in vet_pool)/max(len(vet_pool),1):.1f}")

    with st.expander("Tüm Aday Havuzu & Kısıt Uygunluk Durumu (20 Oyuncu)"):
        status_rows = []
        for c in candidates:
            reasons = []
            if not matches_age(c["Yaş"]):
                reasons.append("Yaş filtresi dışı")
            if not matches_pos(c["Mevki"]):
                reasons.append("Mevki filtresi dışı")
            if c["Maliyet (€M)"] > budget:
                reasons.append("Bonservis üstü")
            if c["Maaş (€M/yıl)"] > max_wage:
                reasons.append("Maaş tavanı üstü")
            if c["Yabancı"] > max_foreign:
                reasons.append("Yabancı sınırı dışı")
            status = "✅ Uygun (Alınabilir)" if not reasons else "❌ " + ", ".join(reasons)
            row = {k: c[k] for k in display_cols}
            row["Durum"] = status
            status_rows.append(row)

        st.dataframe(pd.DataFrame(status_rows), use_container_width=True, hide_index=True)

    d_col1, d_col2 = st.columns(2)
    with d_col1:
        st.markdown("#### Oyuncu Etki Skoru Detayı")
        selected_player = st.selectbox("Oyuncu seçin:", [c["Oyuncu"] for c in candidates])
        p_data = next(c for c in candidates if c["Oyuncu"] == selected_player)
        m1, m2, m3 = st.columns(3)
        m1.metric("Taktik (%35)", f"{p_data['Taktik']:.1f}/10")
        m2.metric("Darboğaz (%30)", f"{p_data['Darboğaz']:.1f}/10")
        m3.metric("Tempo (%20)", f"{p_data['Tempo']:.1f}/10")
        m4, m5 = st.columns(2)
        m4.metric("Maliyet/Yaş (%15)", f"{p_data['Verim']:.1f}/10")
        m5.metric("Toplam Etki", f"{p_data['Etki']:.1f}/10")

    with d_col2:
        st.markdown("#### Gönderilecekler / Kontenjan Açılacaklar")
        departures = [
            {"Oyuncu": "Milot Rashica", "Mevki": "Sağ Kanat", "Durum": "Ayrılık Öncelikli"},
            {"Oyuncu": "Tiago Djaló", "Mevki": "Stoper", "Durum": "Değerlendiriliyor"},
            {"Oyuncu": "Wilfred Ndidi / Václav Černý", "Mevki": "Orta Saha / Kanat", "Durum": "Teklif Gelirse"},
        ]
        st.dataframe(pd.DataFrame(departures), use_container_width=True, hide_index=True)
