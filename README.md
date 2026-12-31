# Media Use and Walking

DSA210 course project

> After more passive media use, do I walk less, and is active media use different?

## Motivation

I spend time on media in two different ways. Sometimes I only consume it, by watching YouTube or scrolling Instagram. Other times I use it to talk to people, through messages and calls. This project uses my own data to explore whether these two kinds of use relate differently to how far I walk.

## Definitions

| Term | Meaning in this project |
|---|---|
| Passive media | YouTube watching and Instagram scrolling |
| Active media | Messages and calls |
| Walking | Daily distance of trips that Google Timeline labels as walking |

## Hypotheses

- **H1:** Days with more passive media use have less walking.
- **H2:** Active media use has a weaker or positive relationship with walking.
- **H3:** More passive media use in the evening is followed by less walking the next day.

For each one, the null hypothesis is that there is no relationship.

## Data

All data is my own, exported from my personal accounts.

| Source | Period | Used for |
|---|---|---|
| Google Timeline | July 2024 to November 2026 | Walking distance, time at home |
| YouTube watch history | September 2019 to November 2026 | Passive media |
| Instagram export | To be added | Passive and active media |

The analysis covers the period where the sources overlap.

**Privacy:** The raw files contain locations and private messages, so they are not in this repository. Only daily totals will be shared.

## Planned method

1. Parse and clean each source.
2. Combine them into one table with one row per day.
3. Explore patterns and visualize them.
4. Test the hypotheses.
5. Build regression and machine learning models, and compare them with a simple baseline.

## Known limitations

- YouTube history shows when a video was opened, not how long it was watched, so watch time must be estimated.
- Instagram may not include scrolling time, so another measure, such as likes, may be needed.
- A day without a recorded walk may be missing data, not zero walking.
- This is observational data about one person. It can show associations, not causes.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Status

- [x] Project question and setup
- [ ] Data parsing and cleaning
- [ ] Exploratory analysis
- [ ] Hypothesis tests
- [ ] Models
- [ ] Final results
