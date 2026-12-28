# election_entry

How many people contest a gram-panchayat head seat in India, and how
are votes distributed among them? A descriptive study of candidate entry across four states,
built on the [in-rolls](https://github.com/in-rolls) local-election data.

The name is the [excess-entry theorem](https://en.wikipedia.org/wiki/Excess_entry_theorem)
(Mankiw and Whinston, 1986): with free entry and a business-stealing
externality, more competitors pile into a market than is efficient.
Here the comparison is descriptive. We observe candidate counts and
vote shares. Assessing excess entry would also require information on
entry costs, the value of office and the consequences for voters.

## Findings

The posts are gram-panchayat heads (sarpanch, mukhiya, pradhan).

**Contestation varies across states.** Mean candidates per recorded contest
range from 3.1–3.9 in Uttarakhand to 12.0 in Bihar. Bihar's 25th percentile
(8) exceeds UP's median (7) and equals Rajasthan's 75th percentile (8).
Effective N is one divided by the sum of squared vote shares. Two candidates
polling 80% and 20% count as 1.47 equally supported candidates.

| state (year) | p25 | p50 | p75 | mean | median effective N |
|---|---|---|---|---|---|
| Uttarakhand (2019) | 2 | 3 | 4 | 3.1 | 2.26 |
| Rajasthan (2020) | 3 | 5 | 8 | 6.0 | — |
| UP (2021) | 5 | 7 | 9 | 7.5 | 3.5 |
| Bihar (2016) | 8 | 11 | 15 | 12.0 | 5.5 |

**Larger fields tend to have lower winning shares.** The typical Bihar
mukhiya wins with 28% of the vote. In 92.36% of contests with usable
tallies, the leader receives less than half and in 66.59% less than a
third. The share below half is 77.51% in UP and 48.22% in Uttarakhand.
Trailing votes exceed the margin over the runner-up exactly when the
leader receives less than half. We count this once. We cannot tell how
voters would choose between the top two candidates.

**Reservation and entry.** Women-reserved and other seats have similar
median candidate counts in several states. In Rajasthan the medians are
five and six, respectively. Among seats without a women's reservation,
SC-reserved seats average more candidates than General seats in Bihar
(14.9 vs 10.7) and UP (8.5 vs 7.2). These comparisons cannot isolate
the effect of reservation.

**Repeated names.** Identical normalized names occur in 3.7% of
Uttarakhand contests and 6.5% of Bihar contests. Each state exceeds one
shuffle of recorded names across its contests (seed 42). Local clustering
alone could produce an excess. Different father or husband names provide
a second comparison, with missing names excluded. Identity and intent
remain uncertain.

## Data

All four sources download at the revisions in `data_sources.json`.

- [`local_elections_rajasthan`](https://github.com/in-rolls/local_elections_rajasthan) — sarpanch 2020
- [`local_elections_bihar`](https://github.com/in-rolls/local_elections_bihar) — mukhiya 2016
- [`local_elections_up`](https://github.com/in-rolls/local_elections_up) — pradhan 2021
- [`local_elections_uttarakhand`](https://github.com/in-rolls/local_elections_uttarakhand) — pradhan 2008/2014/2019

## Reproduce

```bash
pip install -r requirements.txt
python src/build.py        --out tables/candidates.csv.gz
python src/contestation.py --cand tables/candidates.csv.gz
python src/mandates.py     --cand tables/candidates.csv.gz
python src/namesakes.py    --cand tables/candidates.csv.gz
```

Deterministic. `build.py` harmonizes the four datasets to one
candidate-level frame (599,704 records, 87,579 contest groups); the three
analysis scripts write CSVs to `tables/` and PNGs to `figures/`.

## Layout

```
src/build.py          harmonize the four states -> candidate-level frame
src/contestation.py   candidates per seat by reservation/caste/year, quartiles, effective N
src/mandates.py       leading share and fraction below half
src/namesakes.py      same-name candidates per seat vs a chance baseline
tables/               generated CSVs
figures/              generated PNGs
```

## Coverage and denominators

Each recorded contest has equal weight in the tables. The contestation
figure averages year means equally within state. The vote tables and
effective counts require complete, nonnegative candidate votes with a
positive total. See `vote_seats` for that denominator. Raw counts include
records with missing names or unavailable votes.

- **Uttarakhand.** Group by year, district, block, raw panchayat label
  and the listed winner and runner-up names. Keep numeric prefixes and
  parenthetical qualifiers. Use the candidate tally (`प्राप्‍त मत.2`).
  The first two vote fields repeat the winner and runner-up totals.
  Of 18,838 groups, 64 fail a serial, completeness or top-two tally
  check and contribute only to analyses that do not use votes.
- **UP.** Group by district, block and gram panchayat. Despite its name,
  `vote_percentage` holds counts. The next column reports percentages.
  Drop 15 groups with two winners or percentages inconsistent with 100%
  after rounding. Keep 65 groups without votes for entry counts.
- **Bihar.** Join 2016 mukhiya returns to reservations by district,
  block and unit codes. Of 8,402 seat records, 405 lack returns and two
  share a code. Exclude both and 48 groups with repeated serials.
- **Rajasthan.** The 2020 general election cycle includes January 2021
  records. Group by district, samiti and gram panchayat. Exclude 273
  groups with conflicting reservation labels or repeated serials.
  The contesting file lacks candidate votes.

These are provisional contest identifiers. Coverage of unopposed seats,
missing candidates and differences in electorate size could affect
comparisons. In the reservation tables, Open means no women's reservation,
and OBC groups source backward-class labels across different state schemes.

## License / attribution

Analysis code under MIT. Underlying data are the in-rolls local-election
datasets; cite those repos and their sources.

## Pinned election inputs

`data_sources.json` records immutable upstream commits, relative paths and
SHA-256 checksums. Pooch downloads the declared inputs once and verifies
their checksums on reuse. All consumers share
`$INDIA_DATA_HOME/<provider>/<commit>/<relative-path>`; `INDIA_DATA_HOME`
defaults to `~/data`. An existing verified cache supports offline rebuilds.

Run the focused input checks with `python -m unittest discover -s tests`.
