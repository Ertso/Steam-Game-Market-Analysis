# Steam Game Market Analysis

An exploratory data analysis (EDA) project investigating how Steam store prices, review sentiment, genres and popularity indicators relate to each other. The project uses Python, pandas, NumPy and Matplotlib and produces reproducible tables, charts and a short report.

## Research questions

- How are store listings distributed across price bands?
- How does positive review share differ across price bands and genres?
- Are prices associated with review volume or estimated ownership?
- Which genres are most common in the supplied dataset?
- How do current snapshot prices vary across release-year cohorts?

## Getting started

Python 3.11 or later is recommended. From the project directory:

```bash
python -m venv .venv
```

Windows PowerShell: `.venv\Scripts\Activate.ps1`  
macOS/Linux: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
python analysis.py --sample
python -m unittest discover -s tests -v
```

The preview uses 18 real owner-ranked records and works offline after dependencies are installed. Its results are not representative of the Steam market.

### Full analysis

```bash
python download_data.py
python analysis.py
```

The public CSV is large (approximately 534 MB at the time of writing). No Steam API key or Kaggle account is required. Alternatively, download `games.csv` manually from the source below, place it in `data/`, or use `python analysis.py --input path/to/games.csv`. The downloader prints a SHA-256 checksum; save it with the download date to identify the version used. The upstream file is updated over time, so results may change. The full input is not included in the repository.

Use `python analysis.py --min-reviews 100` to change the minimum review count for sentiment and correlation calculations. To explore the notebook, run `jupyter notebook` and open `steam_analysis.ipynb`. It defaults to the bundled preview if the full CSV is absent.

## Methodology

1. Load only the relevant columns, validate the schema, and remove invalid identities and duplicate AppIDs.
2. Exclude obvious demos, playtests, soundtracks and dedicated servers by name; this is a heuristic, not a verified app-type filter.
3. Convert dates and numeric fields; retain missing values rather than treating them as zero.
4. Derive total reviews, positive review ratio, estimated owner midpoint, release year and price band.
5. Aggregate by price band and genre; use medians to reduce sensitivity to extreme values. Genre labels are multi-valued, so counts may overlap.
6. Compare engagement and price with Spearman rank correlation. Review sentiment is calculated for listings with at least 50 reviews by default.
7. Export cleaned data, a quality audit, summary tables, six figures and a Markdown report.

## Key Findings

The analysis was conducted on 147,133 Steam listings after data cleaning and preprocessing.

| Metric | Result |
|---|---:|
| Listings analyzed | 147,133 |
| Zero-price share among known prices | 14.81% |
| Median paid game price | $4.24 |
| Listings with at least 50 reviews | 30,418 |
| Median positive review ratio (50+ reviews) | 82.18% |
| Spearman price-review correlation | 0.14 |

## Conclusion

- Approximately 14.81% of listings with known prices were priced at zero.
- The median price among paid listings was $4.24.
- Listings with at least 50 reviews had a median positive review ratio of 82.18%.
- A weak positive correlation was observed between price and review count, suggesting that price alone is not a strong indicator of engagement.

## Limitations

Review counts are used as a proxy for engagement rather than sales. The dataset represents a snapshot of the Steam market. Zero-price listings are not necessarily permanently free-to-play. Correlation does not imply causation.

## Data sources and attribution

- **Full input:** FronkonGames, *Steam Games Dataset*, [Hugging Face dataset](https://huggingface.co/datasets/FronkonGames/steam-games-dataset), [DOI](https://doi.org/10.57967/hf/0511). The dataset card lists MIT licensing. The project downloads data rather than redistributing the full file. Prices are treated as USD, consistent with the storefront data convention; verify the source currency before using a different dataset.
- **Bundled preview:** Crawlora (2026), *Steam Catalog Dataset — State of Steam 2026*, [repository](https://github.com/Crawlora-org/steam-catalog-data), [sample records](https://raw.githubusercontent.com/Crawlora-org/steam-catalog-data/main/data/sample.jsonl), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The first 18 records of the July 11, 2026 sample were transcribed, selected fields retained, names minimally normalized, price cents converted to dollars and ownership bounds combined to match the full-input CSV schema. The original source is not affiliated with this project. The preview and full dataset are independent snapshots and are never combined.