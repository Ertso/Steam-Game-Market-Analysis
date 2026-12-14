"""Reproducible exploratory analysis of Steam store listings."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
REQUIRED = ['AppID', 'Name', 'Release date', 'Estimated owners', 'Price', 'Positive', 'Negative', 'Peak CCU', 'Genres']
LABELS = ['Free-priced', '$0–5', '$5–15', '$15–30', '$30–60', '$60+']

def load_data(path):
    return pd.read_csv(path, usecols=lambda c: c in REQUIRED + ['Initial price'])

def clean_data(raw):
    missing = set(REQUIRED) - set(raw.columns)
    if missing:
        raise ValueError(f'Missing columns: {sorted(missing)}')
    df = raw.copy().rename(columns={'AppID':'appid','Name':'name','Release date':'release_date',
        'Estimated owners':'owners','Price':'price','Initial price':'initial_price','Positive':'positive',
        'Negative':'negative','Peak CCU':'peak_ccu','Genres':'genres'})
    audit = {'input_rows':len(df)}
    df['appid'] = pd.to_numeric(df.appid, errors='coerce')
    df['name'] = df.name.astype('string').str.strip()
    df = df.loc[df.appid.notna() & df.appid.gt(0) & df.name.notna() & df.name.ne('')].copy()
    audit['invalid_identity_removed'] = audit['input_rows'] - len(df)
    before = len(df)
    df = df.drop_duplicates('appid', keep='first').copy()
    audit['duplicates_removed'] = before - len(df)
    before = len(df)
    # A name heuristic is not a verified Steam app-type filter.
    df = df.loc[~df.name.str.contains(r'\b(?:playtest|demo|soundtrack|dedicated server)\b', case=False, regex=True, na=False)].copy()
    audit['non_game_name_matches_removed'] = before - len(df)
    for c in ['price','positive','negative','peak_ccu'] + (['initial_price'] if 'initial_price' in df else []):
        df[c] = pd.to_numeric(df[c], errors='coerce')
        df[c] = df[c].where(df[c].ge(0) & np.isfinite(df[c]))
    df['release_date'] = pd.to_datetime(df.release_date, format='mixed', errors='coerce')
    df['release_year'] = df.release_date.dt.year.astype('Int64')
    df['total_reviews'] = df.positive + df.negative
    df['positive_ratio'] = df.positive.div(df.total_reviews.where(df.total_reviews.gt(0)))
    ranges = df.owners.astype('string').str.replace(',', '', regex=False).str.extract(r'^\s*(\d+)\s*(?:-|\.\.)\s*(\d+)\s*$').astype(float)
    df['owners_midpoint'] = ranges.mean(axis=1).where(ranges[1].ge(ranges[0]) & ranges[1].gt(0))
    df['price_band'] = pd.cut(df.price, [-np.inf,0,5,15,30,60,np.inf], labels=LABELS, right=False)
    # Explicit boundaries: zero, (0,5), [5,15), etc.
    df.loc[df.price.eq(0), 'price_band'] = LABELS[0]
    df['genres'] = df.genres.fillna('').astype(str)
    audit['output_rows'] = len(df)
    audit['missing_price'] = int(df.price.isna().sum())
    audit['missing_review_ratio'] = int(df.positive_ratio.isna().sum())
    audit['missing_owner_estimate'] = int(df.owners_midpoint.isna().sum())
    return df, audit

def summarize(df, min_reviews=50):
    reviewed = df.loc[df.total_reviews.ge(min_reviews)].copy()
    price = df.groupby('price_band', observed=True).agg(games=('appid','size'), median_reviews=('total_reviews','median'), median_price=('price','median'))
    ratio = reviewed.groupby('price_band', observed=True).positive_ratio.agg(['count','median']).rename(columns={'count':'reviewed_games','median':'median_positive_ratio'})
    price = price.join(ratio)
    g = df.assign(genre=df.genres.str.split(r'[,;]')).explode('genre')
    g['genre'] = g.genre.str.strip()
    g = g.loc[g.genre.ne('')].drop_duplicates(['appid','genre'])
    genres = g.groupby('genre').agg(games=('appid','size'), median_reviews=('total_reviews','median'), median_price=('price','median'))
    genre_ratio = g.loc[g.total_reviews.ge(min_reviews)].groupby('genre').positive_ratio.agg(['count','median']).rename(columns={'count':'reviewed_games','median':'median_positive_ratio'})
    genres = genres.join(genre_ratio).sort_values('games', ascending=False)
    paid = df.loc[df.price.gt(0)]
    years = paid.groupby('release_year').price.agg(['size','median']).rename(columns={'size':'paid_games','median':'median_snapshot_price'})
    correlations = reviewed[['price','total_reviews','positive_ratio','owners_midpoint','peak_ccu']].corr(method='spearman', min_periods=3)
    return reviewed, price, genres, years, correlations

def run(path, output, min_reviews=50, sample=False):
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    df, audit = clean_data(load_data(path))
    if df.empty:
        raise ValueError('No usable records after cleaning')
    reviewed, price, genres, years, corr = summarize(df, min_reviews)
    for name, table in [('price_bands',price),('genres',genres),('release_cohorts',years),('spearman',corr)]:
        table.to_csv(output / f'{name}.csv')
    df.to_csv(output/'cleaned_games.csv',index=False)
    (output/'quality.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    suffix = ' | 18-record preview (not representative)' if sample else ''
    def save(fig, ax, title, filename):
        ax.set_title(title+suffix, fontsize=11)
        fig.tight_layout(); fig.savefig(output/filename,dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(9,4.5)); price.games.plot.bar(ax=ax,rot=0); ax.set(xlabel='Snapshot price band (USD)',ylabel='Listings'); save(fig,ax,'Price distribution','01_price_distribution.png')
    fig, ax = plt.subplots(figsize=(9,4.5)); (100*price.median_positive_ratio).plot.bar(ax=ax,rot=0); ax.set(xlabel='Snapshot price band (USD)',ylabel='Median positive reviews (%)',ylim=(0,100)); save(fig,ax,f'Review sentiment (at least {min_reviews} reviews)','02_review_sentiment.png')
    fig, ax = plt.subplots(figsize=(9,5)); genres.games.head(12).sort_values().plot.barh(ax=ax); ax.set(xlabel='Listings (multiple genres allowed)',ylabel='Genre'); save(fig,ax,'Most common genres','03_genres.png')
    fig, ax = plt.subplots(figsize=(9,5)); points = df.dropna(subset=['price','total_reviews']); ax.scatter(points.price,np.log1p(points.total_reviews),s=12,alpha=.35); ax.set(xlabel='Snapshot price (USD)',ylabel='log(1 + review count)'); save(fig,ax,'Price versus review volume','04_price_popularity.png')
    fig, ax = plt.subplots(figsize=(9,4.5)); years.median_snapshot_price.plot(marker='o',ax=ax); ax.set(xlabel='Release year',ylabel='Median current snapshot price (USD)'); save(fig,ax,'Paid price by release cohort (not historical prices)','05_release_cohorts.png')
    fig, ax = plt.subplots(figsize=(7,5)); image = ax.imshow(corr, vmin=-1,vmax=1,cmap='coolwarm'); ax.set_xticks(range(len(corr)),corr.columns,rotation=35,ha='right'); ax.set_yticks(range(len(corr)),corr.index); fig.colorbar(image,ax=ax,label='Spearman rho');
    for i in range(len(corr)):
        for j in range(len(corr)):
            if pd.notna(corr.iloc[i,j]): ax.text(j,i,f'{corr.iloc[i,j]:.2f}',ha='center',va='center',fontsize=8)
    save(fig,ax,'Rank correlations among reviewed listings','06_correlations.png')
    known_price = df.price.dropna(); paid = known_price[known_price.gt(0)]
    def fmt(n): return f'{n:,.2f}' if pd.notna(n) else 'N/A'
    text = f'''# Analysis results\n\n{'**PREVIEW ONLY: selected owner-ranked titles, not representative of Steam.**' if sample else '**Full input analysis:** results describe the supplied snapshot, not necessarily the entire Steam catalog.'}\n\n- Listings retained: {len(df):,}\n- Zero-price share among known prices: {fmt(100*known_price.eq(0).mean())}%\n- Median paid snapshot price: ${fmt(paid.median())}\n- Listings with at least {min_reviews} reviews: {len(reviewed):,}\n- Median positive review share in that subset: {fmt(100*reviewed.positive_ratio.median())}%\n- Spearman correlation between price and review count in reviewed subset: {fmt(corr.loc['price','total_reviews'])}\n\n## Interpretation\nReview count is an engagement proxy, not sales. Owner ranges are third-party estimates; a midpoint is not an observed count. Zero price does not prove a permanent free-to-play business model. Release cohorts compare prices at collection time, not at launch. Genre memberships overlap. Correlations do not imply causation; release age, marketing, studio size and sampling affect results. Name-based filtering cannot reliably identify every non-game listing. Missing values are excluded per metric, not imputed.\n'''
    (output/'REPORT.md').write_text(text,encoding='utf-8')
    print(text)
    return df, audit

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=ROOT/'data'/'games.csv'); p.add_argument('--output',type=Path,default=ROOT/'outputs'/'full'); p.add_argument('--min-reviews',type=int,default=50); p.add_argument('--sample',action='store_true',help='Run the bundled real-data preview instead of full data')
    args=p.parse_args()
    if args.min_reviews < 1: p.error('--min-reviews must be >= 1')
    if args.sample: args.input=ROOT/'data'/'sample.csv'; args.output=ROOT/'outputs'/'preview' if args.output==ROOT/'outputs'/'full' else args.output
    if not args.input.exists(): p.error('Dataset not found. Run python download_data.py or use --sample.')
    run(args.input,args.output,args.min_reviews,args.sample or args.input.resolve()==(ROOT/'data'/'sample.csv').resolve())
