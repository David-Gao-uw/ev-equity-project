# Electrification and Equity

### Who receives Washington's EV subsidy?

**David Gao** · CSE 163 · Autumn 2026

::: notes
(0:00-0:15) "Washington gives out money for electric cars. I spent the quarter
asking a simple question: who actually gets it?" — 15 seconds, then move on.
:::

---

## Motivation

- Washington **forgoes tax revenue** to subsidise EV purchases
- The exemption is **capped by vehicle price** — it favours expensive cars
- Owning an EV needs **a charger and off-street parking**, which are unevenly distributed
- So: is the subsidy **regressive**? And does the used market change that?

::: notes
(0:15-0:45) Emphasise the policy framing: a tax exemption is a spending choice.
Don't read the bullets; say "the exemption only helps people who can already
afford a new car, and the used market is the only way those cars reach anyone
else."
:::

---

## Four Questions

1. Does EV density track **income**?
2. Do **used** EVs reach lower-income areas more than new ones?
3. Is adoption spreading **beyond King County**?
4. Does the **30-mile policy threshold** show up in used prices?

::: notes
(0:45-1:05) Read these quickly — they are the spine of the talk. Point out that
Q4 is the only one about a specific policy rule, and it is the one that needed
the most careful statistics.
:::

---

## Data and Method

**3 public datasets, 546k rows joined on three keys**

| | |
|---|---|
| WA DOL | 304,258 registered EVs |
| WA DOL | 1,964,093 title and registration events |
| IRS | income by ZIP code |

- Two challenge goals: **Multiple Datasets** and **Result Validity**
- Permutation test (10,000 shuffles) · bootstrap interval · chi-square · Mann-Whitney · OLS with robust errors

::: notes
(1:05-1:30) One sentence per row. Land on "every number is reproducible from
the repo" — that is what the course cares about.
:::

---

## Result 1 — adoption is organised by income

![Median EVs per 1,000 tax returns, by income quartile](figures/fig10_ev_density_by_quartile.png)

**27 → 50 → 85 → 144** per 1,000 returns · Spearman ρ = **0.775** · 5.3× spread

::: notes
(1:30-2:00) This is the headline. "A ZIP in the richest quartile has 5.3 times
the EV density of one in the poorest, and the rank correlation is 0.78 — this
is not a subtle gradient."
:::

---

## Result 2 — the used market reaches downward

![Used share of acquisitions by income quartile](figures/fig11_used_share_by_quartile.png)

**46% → 31%** used share from poorest to richest quartile (χ² = 7,519, V = 0.12)

*Half of all records are renewals coded "used" — counting them hides this.*

::: notes
(2:00-2:30) "The interesting part is the direction: used cars are 46% of what
arrives in the poorest quartile and 31% in the richest. The catch is that half
the file is renewals, which are all coded used — excluding them is what makes
the pattern appear."
:::

---

## Result 3 — spreading, but contracting

**King County's share of new EV titles: 64% (2016) → 51% (2025)**

**Statewide new titles fell 8.0% in 2025** — first decline in the series

## Result 4 — the threshold is real but small

**+4.7%** price jump at exactly 30 miles (p ≈ 1×10⁻⁷), holding age and mileage fixed

::: notes
(2:30-2:50) Two findings in 20 seconds: diffusion plus a turning point, and a
small but precise policy signature. Say "small" explicitly — 4.7% is not the
story; the story is that a threshold you cannot see in the raw data is visible
once you control for vehicle age.
:::

---

## Takeaway

- The subsidy **concentrates 5.3×** in the richest quartile — but the used market carries those cars **downward**
- A **4.7% eligibility premium** exists, tiny next to the exemption's value
- **Limits:** ZIP-level, registered not driven, 9% of sales have a price — no causal claims

**Future work:** tract-level income, model fixed effects, a no-subsidy comparison state

::: notes
(2:50-3:00) End on the limitation rather than a flourish — it signals
credibility. "I can't tell you the subsidy caused this, only where it lands."
:::
