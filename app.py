import os
import itertools
import pandas as pd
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

    c1, c2, c3 = st.columns(3)
    budget = c1.slider("Maksimum Transfer Bütçesi (€M)", 5.0, 25.0, 15.0, 0.5)
    max_foreign = c2.slider("Maksimum Yabancı Kontenjanı", 0, 4, 2, 1)
    age_filter = c3.multiselect("Yaş Segmenti Filtresi", ["Genç (<=23)", "Orta Yaş (24-27)", "Tecrübeli (28+)"], default=["Genç (<=23)", "Orta Yaş (24-27)", "Tecrübeli (28+)"])

    candidates = [
        {"Oyuncu / Profil": "Bitirici Kanat/Forvet", "Mevki": "FW/W", "Yaş": "Orta Yaş (24-27)", "Maliyet_Sınıfı": "Pahalı (€6M+)", "Maliyet (€M)": 6.5, "Yabancı": 1, "Etki": 8.8, "Çözdüğü Darboğaz": "Bitiricilik (%13.0 -> %15+)"},
        {"Oyuncu / Profil": "Dinamik 8 Numara", "Mevki": "CM", "Yaş": "Orta Yaş (24-27)", "Maliyet_Sınıfı": "Orta (€3.5-6M)", "Maliyet (€M)": 5.5, "Yabancı": 1, "Etki": 8.2, "Çözdüğü Darboğaz": "Deplasman geçiş kontrolü"},
        {"Oyuncu / Profil": "Yerli Sol/Sağ Bek", "Mevki": "FB", "Yaş": "Genç (<=23)", "Maliyet_Sınıfı": "Ucuz (€0-3M)", "Maliyet (€M)": 3.0, "Yabancı": 0, "Etki": 6.4, "Çözdüğü Darboğaz": "Yerli rotasyon & bek derinliği"},
        {"Oyuncu / Profil": "Lider Stoper", "Mevki": "CB", "Yaş": "Orta Yaş (24-27)", "Maliyet_Sınıfı": "Orta (€3.5-6M)", "Maliyet (€M)": 5.0, "Yabancı": 1, "Etki": 7.5, "Çözdüğü Darboğaz": "Savunma dönüşümü (%29.4)"},
        {"Oyuncu / Profil": "Yerli Genç 6 Numara", "Mevki": "DM", "Yaş": "Genç (<=23)", "Maliyet_Sınıfı": "Ucuz (€0-3M)", "Maliyet (€M)": 2.5, "Yabancı": 0, "Etki": 5.8, "Çözdüğü Darboğaz": "Orta saha direnci"},
        {"Oyuncu / Profil": "Tecrübeli Golcü", "Mevki": "ST", "Yaş": "Tecrübeli (28+)", "Maliyet_Sınıfı": "Pahalı (€6M+)", "Maliyet (€M)": 7.5, "Yabancı": 1, "Etki": 7.9, "Çözdüğü Darboğaz": "Ceza sahası bitiriciliği"},
    ]

    filtered = [c for c in candidates if c["Yaş"] in age_filter]
    best_combo, best_impact = [], -1.0
    for r in range(1, min(3, len(filtered)) + 1):
        for combo in itertools.combinations(filtered, r):
            if sum(c["Maliyet (€M)"] for c in combo) <= budget and sum(c["Yabancı"] for c in combo) <= max_foreign:
                imp = sum(c["Etki"] for c in combo)
                if imp > best_impact:
                    best_impact = imp
                    best_combo = list(combo)

    st.markdown("#### Önerilen Optimal Transfer Paketi")
    if best_combo:
        st.success(f"Toplam Maliyet: **€{sum(c['Maliyet (€M)'] for c in best_combo):.1f}M** | Toplam Etki Skoru: **{best_impact:.1f}**")
        st.dataframe(pd.DataFrame(best_combo), use_container_width=True, hide_index=True)
    else:
        st.warning("Seçilen kısıtlara uygun kombinasyon bulunamadı. Bütçeyi veya yabancı sınırını artırın.")

    st.markdown("#### Tüm Aday Havuzu (Yaş × Maliyet Matrisi)")
    st.dataframe(pd.DataFrame(filtered), use_container_width=True, hide_index=True)
