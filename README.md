# zippto-night-owl
Live dashboard: https://zippto-night-owl-lnyb98ylvldpwvzml2pvrj.streamlit.app/

# Zippto Night Owl: night delivery analysis

India AI Open, Round 2 (Data Analyst build). Do midnight-to-4 AM orders make money, and does free delivery build a habit?

## Links
- Live dashboard: https://zippto-night-owl-lnyb98ylvldpwvzml2pvrj.streamlit.app/ (if asleep, click "Yes, get this app back up" and wait about a minute)
- Report: https://github.com/himajaganteda/zippto-night-owl/blob/main/reports/analysis_report.pdf
- CFO memo: https://github.com/himajaganteda/zippto-night-owl/blob/main/reports/cfo_memo.pdf

## Headline
- Recommendation: stop free night delivery, cut night service in Gurugram and Hyderabad (saves about Rs 5.3 lakh per 8 weeks), and test Bengaluru and Mumbai for 4 weeks.
- Night orders earn Rs 48.71 before store cost but lose Rs 21.52 after it; day orders earn Rs 97.17. A night store needs about 47 orders a night; the average is about 33.
- Free night delivery raised night orders per user by 14.85% but cut margin per user by Rs 12.48, and the lift faded to about 0 by week 8.
- Night users' day ordering did not change (bonus analysis).

## Repo
- `02_pipeline.ipynb`: cleaning, unit economics, experiment, the 12 answers and the bonus analysis
- `01_explore.ipynb`: first exploration of the raw data
- `app/app.py`: Streamlit dashboard
- `reports/`: analysis report, CFO memo, answers.csv

## How to run
1. Download the dataset from the brief and unzip it into `data/` (not committed).
2. `pip install -r requirements.txt scipy statsmodels`
3. Run `02_pipeline.ipynb` top to bottom, then `streamlit run app/app.py`.

## Key assumptions
- Night = 00:00-03:59 IST; legacy_pos timestamps are UTC and shifted by +5:30.
- Duplicates are removed by order_id, then test orders.
- Refund rows (order_id ending in -R) are linked to the original order.
- Margin follows cost_sheet.json: 22% of (GMV - discount) + delivery fee, minus rider cost by hour, Rs 7 packaging and the night store cost for every night-enabled store, every night.
- Experiment results use all assigned users, including those with no orders.
