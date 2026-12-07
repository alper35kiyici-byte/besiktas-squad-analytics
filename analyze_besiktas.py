import os
import itertools
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(OUT_DIR, exist_ok=True)

RIVALS = ["Besiktas", "Galatasaray", "Fenerbahce", "Trabzonspor"]


def compute_team_stats(df: pd.DataFrame, team: str) -> dict:
    home = df[df["HomeTeam"] == team]
    away = df[df["AwayTeam"] == team]
    mp = len(home) + len(away)
    if mp == 0:
        return {}

    pts = (
        (home["FTR"] == "H").sum() * 3
        + (home["FTR"] == "D").sum()
        + (away["FTR"] == "A").sum() * 3
        + (away["FTR"] == "D").sum()
    )
    gf = home["FTHG"].sum() + away["FTAG"].sum()
    ga = home["FTAG"].sum() + away["FTHG"].sum()
    shots = home["HS"].sum() + away["AS"].sum()
    sot = home["HST"].sum() + away["AST"].sum()
    shots_against = home["AS"].sum() + away["HS"].sum()
    sot_against = home["AST"].sum() + away["HST"].sum()

    home_pts = (home["FTR"] == "H").sum() * 3 + (home["FTR"] == "D").sum()
    away_pts = (away["FTR"] == "A").sum() * 3 + (away["FTR"] == "D").sum()

    return {
        "Team": team,
        "MP": int(mp),
        "Pts": int(pts),
        "PPG": round(pts / mp, 2),
        "Home_PPG": round(home_pts / max(len(home), 1), 2),
        "Away_PPG": round(away_pts / max(len(away), 1), 2),
        "GF_pg": round(gf / mp, 2),
        "GA_pg": round(ga / mp, 2),
        "GD": int(gf - ga),
        "Shots_pg": round(shots / mp, 2),
        "SoT_pg": round(sot / mp, 2),
        "Shot_Acc_%": round((sot / shots) * 100, 1) if shots else 0.0,
        "Goal_Conv_%": round((gf / shots) * 100, 1) if shots else 0.0,
        "SoT_Against_pg": round(sot_against / mp, 2),
        "GA_per_SoT_%": round((ga / sot_against) * 100, 1) if sot_against else 0.0,
    }


def optimize_transfers(budget_m: float = 15.0, max_foreign: int = 2, max_players: int = 3):
    """0-1 Knapsack optimization for Beşiktaş transfer targets under budget & foreign-player constraints."""
    candidates = [
        {"name": "Bitirici Kanat/Forvet (24y)", "pos": "FW/W", "cost": 6.5, "foreign": 1, "impact": 8.8},
        {"name": "Dinamik 8 Numara (25y)", "pos": "CM", "cost": 5.5, "foreign": 1, "impact": 8.2},
        {"name": "Yerli Sol/Sağ Bek (23y)", "pos": "FB", "cost": 3.0, "foreign": 0, "impact": 6.4},
        {"name": "Lider Stoper (26y)", "pos": "CB", "cost": 5.0, "foreign": 1, "impact": 7.5},
        {"name": "Yerli Genç 6 Numara (21y)", "pos": "DM", "cost": 2.5, "foreign": 0, "impact": 5.8},
        {"name": "Tecrübeli Golcü (29y)", "pos": "ST", "cost": 7.5, "foreign": 1, "impact": 7.9},
    ]

    best_combo = []
    best_impact = -1.0
    for r in range(1, max_players + 1):
        for combo in itertools.combinations(candidates, r):
            total_cost = sum(c["cost"] for c in combo)
            total_foreign = sum(c["foreign"] for c in combo)
            if total_cost <= budget_m and total_foreign <= max_foreign:
                total_impact = sum(c["impact"] for c in combo)
                if total_impact > best_impact:
                    best_impact = total_impact
                    best_combo = list(combo)

    return candidates, best_combo, round(best_impact, 2)


def main():
    df_2526 = pd.read_csv(os.path.join(DATA_DIR, "superlig_2526.csv"))
    df_2627 = pd.read_csv(os.path.join(DATA_DIR, "superlig_2627.csv"))

    rivals_2627 = pd.DataFrame([compute_team_stats(df_2627, t) for t in RIVALS]).sort_values("PPG", ascending=False)
    bjk_2526 = compute_team_stats(df_2526, "Besiktas")
    bjk_2627 = compute_team_stats(df_2627, "Besiktas")

    print("=== 1. BEŞİKTAŞ SEZON KIYASLAMASI (2025-26 vs 2026-27) ===")
    print(pd.DataFrame([{"Season": "2025-26", **bjk_2526}, {"Season": "2026-27", **bjk_2627}]).to_string(index=False))

    print("\n=== 2. SÜPER LİG ZİRVE KIYASLAMASI (2026-27) ===")
    print(rivals_2627.to_string(index=False))

    # Chart 1: Rivals Benchmarking (2026-27) - NBA-style high-clarity horizontal/vertical bars
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    colors = ["#E30A17" if t == "Besiktas" else "#64748B" for t in rivals_2627["Team"]]

    metrics = [
        ("PPG", "Maç Başı Puan (PPG)", 3.2, lambda r: f"{r['PPG']:.2f}\n({int(r['Pts'])} P)"),
        ("SoT_pg", "Maç Başı İsabetli Şut", 8.5, lambda r: f"{r['SoT_pg']:.2f}\n(%{r['Shot_Acc_%']:.0f})"),
        ("Goal_Conv_%", "Şut-Gol Dönüşüm (%)", 18.5, lambda r: f"%{r['Goal_Conv_%']:.1f}\n({r['GF_pg']:.2f} G)"),
    ]

    for ax, (col, title, ylim, fmt) in zip(axes, metrics):
        bars = ax.bar(rivals_2627["Team"], rivals_2627[col], color=colors, width=0.58)
        ax.set_title(title, fontweight="bold", pad=10)
        ax.set_ylim(0, ylim)
        ax.tick_params(axis="x", rotation=15)
        ax.grid(axis="y", linestyle=":", alpha=0.6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for bar, (_, row) in zip(bars, rivals_2627.iterrows()):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + ylim * 0.02,
                fmt(row),
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold" if row["Team"] == "Besiktas" else "normal",
            )

    plt.suptitle("Beşiktaş vs Süper Lig Rakipleri (2026-27 | 13 Maç)", fontsize=13.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "besiktas_vs_rivals_2627.png"), dpi=300)
    plt.close()

    # Chart 2: Beşiktaş Home vs Away Bottleneck (2025-26 vs 2026-27)
    fig, ax = plt.subplots(figsize=(9.5, 5))
    labels = ["İç Saha PPG", "Deplasman PPG", "Maç Başı Gol", "Maç Başı Yenilen Gol"]
    v25 = [bjk_2526["Home_PPG"], bjk_2526["Away_PPG"], bjk_2526["GF_pg"], bjk_2526["GA_pg"]]
    v26 = [bjk_2627["Home_PPG"], bjk_2627["Away_PPG"], bjk_2627["GF_pg"], bjk_2627["GA_pg"]]
    x = range(len(labels))
    b1 = ax.bar([i - 0.19 for i in x], v25, width=0.36, label="2025-26 (34 Maç)", color="#64748B")
    b2 = ax.bar([i + 0.19 for i in x], v26, width=0.36, label="2026-27 (13 Maç)", color="#111111")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontweight="bold")
    ax.set_ylim(0, 3.3)
    ax.set_title("Beşiktaş İç Saha / Deplasman & Gol Dengesi (Darboğaz Analizi)", fontsize=12.5, fontweight="bold", pad=12)
    ax.legend(frameon=False)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for bars, color in [(b1, "#475569"), (b2, "#111111")]:
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.06, f"{h:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold", color=color)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "besiktas_home_away_bottleneck.png"), dpi=300)
    plt.close()

    # 3. Transfer Optimization
    candidates, best_combo, best_impact = optimize_transfers()
    print("\n=== 3. TRANSFER OPTİMİZASYON MODELİ (Bütçe <= €15M, Max 2 Yabancı, Max 3 Oyuncu) ===")
    for c in best_combo:
        print(f" - {c['name']} | {c['pos']} | €{c['cost']}M | Yabancı: {c['foreign']} | Etki: {c['impact']}")
    print(f"Toplam Maliyet: €{sum(c['cost'] for c in best_combo):.1f}M | Toplam Etki Skoru: {best_impact}")

    # Chart 3: Transfer Optimization (NBA-style horizontal bars with cost & foreign tags)
    fig, ax = plt.subplots(figsize=(10.5, 5))
    selected_names = {c["name"] for c in best_combo}
    sorted_cands = sorted(candidates, key=lambda c: c["impact"])
    names = [c["name"] for c in sorted_cands]
    impacts = [c["impact"] for c in sorted_cands]
    bar_colors = ["#E30A17" if n in selected_names else "#64748B" for n in names]
    bars = ax.barh(names, impacts, color=bar_colors, height=0.6)
    ax.set_xlim(0, max(impacts) + 3.2)
    ax.set_xlabel("Beklenen Katkı / Darboğaz Çözüm Skoru")
    ax.set_title("Transfer Optimizasyonu: Seçilen Paket (Kırmızı) vs Diğer Adaylar", fontsize=12.5, fontweight="bold", pad=12)
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for bar, c in zip(bars, sorted_cands):
        tag = "Yabancı" if c["foreign"] else "Yerli"
        ax.text(
            bar.get_width() + 0.15,
            bar.get_y() + bar.get_height() / 2,
            f"{c['impact']:.1f}  (€{c['cost']:.1f}M | {tag})",
            va="center",
            ha="left",
            fontsize=9,
            fontweight="bold" if c["name"] in selected_names else "normal",
        )
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "transfer_optimization_summary.png"), dpi=300)
    plt.close()


if __name__ == "__main__":
    main()
