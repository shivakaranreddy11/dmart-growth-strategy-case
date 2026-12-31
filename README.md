# DMart's next ₹500 crore: stores or online?

In August 2026, DMart approved up to ₹500 crore more for DMart Ready, its loss-making online grocery arm. This case asks whether that money would do more in new stores, and what DMart Ready must achieve to deserve it.

![DMart growth since FY23](results/growth.svg)

## What the numbers show

1. **Growth comes from more shoppers and more space, not bigger baskets.** From FY23 to FY26, revenue rose 60%, customer bills 54% and store space 54%. Spending per bill rose only 4%, from ₹1,621 to ₹1,683, before inflation.
2. **Each square foot sold slightly less last year.** Sales per sq ft fell 1.4% in FY26, as DMart opened 85 stores, 58 of them in the last quarter. Growth at older stores slowed from 24.2% to 8.1% in three years.
3. **DMart Ready is growing, but losing more as it grows.** It lost ₹7.50 on every ₹100 of sales in FY26. Each *additional* ₹100 of sales came with ₹10 of additional loss.
4. **₹500 crore is not much time.** It covers about 1.6 years of losses at the FY26 level.

## The comparison

![Value of online and stores](results/choice.svg)

- **New stores:** about ₹33 of value for every ₹100 invested (₹14 to ₹54 in most simulated cases).
- **DMart Ready:** matches that if it reaches a profit margin of only about **1% within four years**, because it already sells over ₹4,000 crore a year. If the margin stays at today's level, it destroys value.

**Recommendation:** keep stores as the main investment, and release the online money in stages, each tied to a lower loss per ₹100 of sales. See [DECISION_MEMO.md](DECISION_MEMO.md).

## Method

1. Break growth into bills, space and spending per bill, using DMart's published figures.
2. Value a new store over ten years: cost per sq ft, a three-year build-up, stock, tax and sales taken from nearby DMart stores.
3. Value DMart Ready under different future margins, and find the margin at which the two choices are equal.
4. Vary the store assumptions 5,000 times to see how much the answer moves.

`data/facts.csv` gives the source of every reported figure. `data/assumptions.csv` lists the estimates with low and high values.

## Limits

- This uses public information only. DMart does not publish profit by store or by city.
- The cost of a new store (about ₹47 crore) is total FY26 capital spending divided by stores opened, so it includes land and distribution centres.
- The value of each business after year ten is a large part of the total. With half that end value, new stores roughly break even. The online margin needed stays between 0.6% and 1.4%.
- DMart Ready opened eight fulfilment centres in FY26 and left seven cities in the following quarter, so FY26 may overstate its future losses.
- FY22 is left out of the growth rates because Covid restrictions reduced store visits.

## Run it

Python 3.9+, no packages needed.

```bash
python3 analysis.py
python3 -m unittest test_case
```

Independent student case study. Not connected with or endorsed by Avenue Supermarts, and not investment advice. MIT licence for the code.
