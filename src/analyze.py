"""Test the hypothesis and draw the charts.

Hypothesis: a star's first 10 years (hit rate, quality, a consistent genre "brand")
set up a stardom that later flops did not undo.

Writes summary tables to data/processed/ and charts to charts/.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

from config import CHARTS, PROCESSED

EARLY, LATE, NEUTRAL = "#257de0", "#f47230", "#9a9a9a"
VERDICT_COLORS = {"hit": EARLY, "average": NEUTRAL, "flop": LATE, "unknown": "#d6d6d6"}
TEXT, MUTED = "#191919", "#666666"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": "#cccccc", "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#eeeeee",
    "axes.titlecolor": TEXT, "axes.titlesize": 11, "figure.dpi": 150,
})


def load():
    df = pd.read_csv(PROCESSED / "star_films.csv")
    # Main analysis uses credited lead and supporting roles only, not cameos or bit parts.
    return df[df.role_type.isin(["lead", "supporting"])]


def genre_concentration(genres):
    """Share of films whose first-listed genre is the star's most common one (0-1)."""
    g = genres.dropna()
    return g.value_counts(normalize=True).iloc[0] if len(g) else np.nan


def phase_summary(df):
    def agg(g):
        known = g[g.verdict != "unknown"]
        return pd.Series({
            "films": len(g),
            "films_with_verdict": len(known),
            "hit_rate": (known.verdict == "hit").mean() if len(known) else np.nan,
            "flop_rate": (known.verdict == "flop").mean() if len(known) else np.nan,
            "mean_imdb_rating": g.imdb_rating.mean(),
            "median_imdb_votes": g.imdb_votes.median(),
            "median_gross_adj_usd": g.gross_adj_usd.median(),
            "top_genre": g.primary_genre.mode().iloc[0] if g.primary_genre.notna().any() else None,
            "genre_concentration": genre_concentration(g.primary_genre),
        })
    return df.groupby(["group", "star", "career_phase"]).apply(agg, include_groups=False).reset_index()


def flop_recovery(df):
    """After a late-career flop, how did the star's *next* film do on audience interest?

    Compares IMDb votes of the next film with the star's late-career median. A ratio near
    or above 1 means the flop did not dent the audience's interest in the star.
    """
    rows = []
    for star, g in df[df.career_phase == "late"].sort_values("release_year").groupby("star"):
        g = g.reset_index(drop=True)
        median_votes = g.imdb_votes.median()
        for i in g.index[g.verdict == "flop"]:
            if i + 1 < len(g) and median_votes:
                rows.append({"star": star, "flop": g.film[i], "flop_year": g.release_year[i],
                             "next_film": g.film[i + 1],
                             "next_votes_vs_median": g.imdb_votes[i + 1] / median_votes})
    return pd.DataFrame(rows)


def chart_timelines(df):
    stars = df[df.group == "star"].star.unique()
    fig, axes = plt.subplots(len(stars), 1, figsize=(10, 2.1 * len(stars)), sharex=True)
    for ax, star in zip(np.atleast_1d(axes), stars):
        g = df[df.star == star]
        ax.axvspan(-0.5, 9.5, color=EARLY, alpha=0.06, lw=0)
        sizes = 8 + 120 * np.sqrt(g.imdb_votes.fillna(0) / max(df.imdb_votes.max(), 1))
        ax.scatter(g.career_year, g.imdb_rating, s=sizes, c=g.verdict.map(VERDICT_COLORS),
                   edgecolor="white", linewidth=1, zorder=3)
        ax.set_ylim(1, 10)
        ax.set_title(star, loc="left", fontweight="bold")
        ax.set_ylabel("IMDb rating")
    np.atleast_1d(axes)[-1].set_xlabel("Years since debut  (shaded = first 10 years; dot size = IMDb votes)")
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, label=v, markersize=7)
               for v, c in VERDICT_COLORS.items()]
    fig.legend(handles=handles, loc="upper right", ncol=4, frameon=False)
    fig.suptitle("Career timelines: every film, rated and sized by audience", x=0.01, ha="left",
                 fontsize=13, color=TEXT)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(CHARTS / "career_timelines.png")
    plt.close(fig)


def chart_early_vs_late(summary, metric, label, fname, fmt="{:.0%}"):
    s = summary.pivot_table(index=["group", "star"], columns="career_phase", values=metric).reset_index()
    s = s.sort_values(["group", "early"], ascending=[False, True])
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(s) + 1.2))
    y = np.arange(len(s))
    ax.hlines(y, s.early, s.late, color="#cccccc", lw=2, zorder=1)
    ax.scatter(s.early, y, color=EARLY, s=60, zorder=3, label="First 10 years", edgecolor="white")
    ax.scatter(s.late, y, color=LATE, s=60, zorder=3, label="After year 10", edgecolor="white")
    for yi, (e, l) in enumerate(zip(s.early, s.late)):
        if pd.notna(e):
            ax.annotate(fmt.format(e), (e, yi), xytext=(0, 7), textcoords="offset points",
                        ha="center", fontsize=8, color=MUTED)
    ax.set_yticks(y, [f"{n}{' (comparison)' if g == 'comparison' else ''}" for g, n in zip(s.group, s.star)])
    ax.set_xlabel(label)
    if fmt.endswith("%}"):
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(CHARTS / fname)
    plt.close(fig)


def chart_genre_brand(df):
    stars = df[df.group == "star"]
    top = stars.primary_genre.value_counts().index[:8]
    share = (stars[stars.primary_genre.isin(top)]
             .groupby(["star", "career_phase"]).primary_genre.value_counts(normalize=True)
             .unstack(fill_value=0)[top])
    fig, ax = plt.subplots(figsize=(9, 0.4 * len(share) + 1.5))
    im = ax.imshow(share.values, cmap="Blues", vmin=0, vmax=max(share.values.max(), 0.01), aspect="auto")
    ax.set_xticks(range(len(top)), top, rotation=30, ha="right")
    ax.set_yticks(range(len(share)), [f"{s} - {p}" for s, p in share.index])
    ax.grid(False)
    fig.colorbar(im, ax=ax, label="Share of films", shrink=0.8)
    ax.set_title("Genre brand: what each star was known for, early vs late", loc="left")
    fig.tight_layout()
    fig.savefig(CHARTS / "genre_brand.png")
    plt.close(fig)


def main():
    CHARTS.mkdir(exist_ok=True)
    df = load()
    summary = phase_summary(df)
    recovery = flop_recovery(df)
    summary.to_csv(PROCESSED / "phase_summary.csv", index=False)
    recovery.to_csv(PROCESSED / "flop_recovery.csv", index=False)

    chart_timelines(df)
    chart_early_vs_late(summary, "hit_rate", "Hit rate (worldwide gross at least 2.5x budget)", "hit_rate_early_vs_late.png")
    chart_early_vs_late(summary, "mean_imdb_rating", "Average IMDb rating", "rating_early_vs_late.png", fmt="{:.1f}")
    chart_genre_brand(df)

    print(summary.round(2).to_string())
    if len(recovery):
        print("\nAfter a late flop, next film's IMDb votes vs late-career median:")
        print(recovery.groupby("star").next_votes_vs_median.median().round(2).to_string())


if __name__ == "__main__":
    main()
