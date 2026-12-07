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

    # Chart 1: Rivals Benchmarking (2026-27)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    colors = ["#111111" if t == "Besiktas" else "#888888" for t in rivals_2627["Team"]]

    axes[0].bar(rivals_2627["Team"], rivals_2627["PPG"], color=colors)
    axes[0].set_title("Maç Başı Puan (PPG)")
    axes[0].set_ylim(0, 3.0)

    axes[1].bar(rivals_2627["Team"], rivals_2627["SoT_pg"], color=colors)
    axes[1].set_title("Maç Başı İsabetli Şut")

    axes[2].bar(rivals_2627["Team"], rivals_2627["Goal_Conv_%"], color=colors)
    axes[2].set_title("Şut-Gol Dönüşüm (%)")

    for ax in axes:
        ax.tick_params(axis="x", rotation=15)
        ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.suptitle("Beşiktaş vs Süper Lig Rakipleri (2026-27)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "besiktas_vs_rivals_2627.png"), dpi=200)
    plt.close()

    # Chart 2: Beşiktaş Home vs Away Bottleneck (2025-26 vs 2026-27)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    labels = ["İç Saha PPG", "Deplasman PPG", "Maç Başı Gol", "Maç Başı Yenilen Gol"]
    v25 = [bjk_2526["Home_PPG"], bjk_2526["Away_PPG"], bjk_2526["GF_pg"], bjk_2526["GA_pg"]]
    v26 = [bjk_2627["Home_PPG"], bjk_2627["Away_PPG"], bjk_2627["GF_pg"], bjk_2627["GA_pg"]]
    x = range(len(labels))
    ax.bar([i - 0.18 for i in x], v25, width=0.36, label="2025-26", color="#777777")
    ax.bar([i + 0.18 for i in x], v26, width=0.36, label="2026-27", color="#111111")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_title("Beşiktaş İç Saha / Deplasman & Gol Dengesi")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "besiktas_home_away_bottleneck.png"), dpi=200)
    plt.close()

    # 3. Transfer Optimization
    candidates, best_combo, best_impact = optimize_transfers()
    print("\n=== 3. TRANSFER OPTİMİZASYON MODELİ (Bütçe <= €15M, Max 2 Yabancı, Max 3 Oyuncu) ===")
    for c in best_combo:
        print(f" - {c['name']} | {c['pos']} | €{c['cost']}M | Yabancı: {c['foreign']} | Etki: {c['impact']}")
    print(f"Toplam Maliyet: €{sum(c['cost'] for c in best_combo):.1f}M | Toplam Etki Skoru: {best_impact}")

    # Chart 3: Transfer Optimization
    fig, ax = plt.subplots(figsize=(8, 4.5))
    selected_names = {c["name"] for c in best_combo}
    names = [c["name"] for c in candidates]
    impacts = [c["impact"] for c in candidates]
    bar_colors = ["#111111" if n in selected_names else "#cccccc" for n in names]
    ax.barh(names, impacts, color=bar_colors)
    ax.set_xlabel("Beklenen Katkı / Darboğaz Çözüm Skoru")
    ax.set_title("Transfer Optimizasyonu: Seçilen Paket (Siyah) vs Diğer Adaylar")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "transfer_optimization_summary.png"), dpi=200)
    plt.close()


if __name__ == "__main__":
    main()
