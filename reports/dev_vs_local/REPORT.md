# Dev vs local NSE stock data

Period: 13 Aug 2021 to 24 Dec 2026. Run on 27 Dec 2026.

- **Dev:** `cusp-money-public-data` (`StockInfo`, `StockPrice`, `EquityCorporateAction`), NSE rows.
- **Local:** `stock-data` (`StockInfo`, `StockPriceDaily`, `CorporateActions`), collected from NSE's MCP servers.

## Summary

- **Prices agree.** 2,861,555 of 2,862,517 local rows match dev on open, high, low, close and previous close (tolerance 0.005). No row differs. The other 962 are missing in dev.
- **Local has real gaps:** 6,898 rows across 22 symbols, almost all history under an older ticker.
- **Corporate actions are where dev is weakest:** 1,004 actions sit only under BSE, and 149 dividends have a lower amount than local.
- No whole trading day is missing on either side.
- Volume is not compared: the dev rows sampled have none.

## Price rows missing in dev: 962

961 were confirmed against NSE's daily file. One (8 Aug 2022) could not be checked.

| Symbol | Rows | From | To |
|---|---|---|---|
| NV20 | 482 | 2024-03-20 | 2026-02-26 |
| PDSL | 130 | 2022-02-17 | 2022-08-26 |
| MIDSELIETF | 95 | 2023-12-20 | 2024-05-09 |
| NIF100IETF | 95 | 2023-12-20 | 2024-05-09 |
| PCBL | 60 | 2022-01-13 | 2022-04-11 |
| LOWVOLIETF | 50 | 2023-12-20 | 2024-02-29 |
| NV20IETF | 50 | 2023-12-20 | 2024-02-29 |

## Price rows in dev but not in local: 40,697

| What NSE's daily file shows | Rows | Meaning |
|---|---|---|
| SME or other series (SM, ST, P1, N6) | 33,678 | Expected: local holds only EQ, BE and BZ |
| Equity under an older ticker | 6,891 | **Local gap** |
| Equity under the same ticker | 7 | **Local gap** |
| Not found | 81 | Not explained |
| No usable file (8 Aug 2022) | 40 | Not checked |

Older tickers were matched where open, high, low, close and previous close were all identical.

| Symbol | Older ticker | Rows missing in local |
|---|---|---|
| SBIBANKNIF | SETFNIFBK | 1,290 |
| SBINIFTY50 | SETFNIF50 | 1,290 |
| SBIGOLD | SETFGOLD | 1,191 |
| SENSEXIETF | ICICISENSX | 581 |
| GOLDIETF | ICICIGOLD | 581 |
| NIFTYIETF | ICICINIFTY | 581 |
| BANKIETF | ICICIBANKN | 322 |
| PATANJALI | RUCHI | 226 |
| LTGILTBEES | NETFLTGILT | 180 |
| DIVOPPBEES | NETFDIVOPP | 180 |
| ZFCVINDIA | WABCOINDIA | 156 |
| SEPC | SHRIRAMEPC | 140 |
| RBA | BURGERKING | 127 |
| KEEPLEARN | DALALSTCOM | 42 |
| ESSENTIA | INTEGRA | 4 |

Six of the seven same-ticker rows are BZ stocks on 4 Nov 2021 where dev's prices also differ from NSE's file.

## Symbols local does not have at all: 196

These are dev symbols with an equity series. Nine of them traded in EQ, BE or BZ on 24 Dec 2026: BAFNAPH, BHAGYANGR, DCMFINSERV, NATCAPSUQ, QUINTEGRA, RETAIL, TIKONA, VIJIFIN, VTMLTD. The rest include stocks that stopped trading and older tickers such as SETFGOLD.

No local symbol is absent from dev.

## Corporate actions

Splits, bonuses, rights and dividends, for symbols local holds. Meetings, interest and distributions are not compared. Rights are compared on date only.

| Type | Agree | Dev has it only under BSE | Not in dev | Not in local |
|---|---|---|---|---|
| Dividend | 7,007 | 960 | 10 | 11 |
| Split | 265 | 12 | 49 | 0 |
| Bonus | 245 | 23 | 1 | 0 |
| Rights | 194 | 9 | 2 | 0 |

- **BSE only:** dev has the action on that date with `exchange_code` 2 but not 1. Anything reading NSE actions alone will miss it.
- **Splits not in dev:** 48 of 49 were inferred by local from price jumps (mostly ETF units), so no exchange record backs them. The other is KSHITIJPOL, 27 Oct 2022.
- **Bonus not in dev:** TVSMOTOR's is a preference-share (NCRPS) issue. Local labels it `BONUS` with price factor 1, so prices are unaffected.
- **Dividend amounts differ: 151.** Dev is lower in 149; in 144 of those, dev's own subject text lists two or more amounts while `dividend_amount` holds less than their total. Dev is higher in the other 2, where it has overlapping records.

## Also seen in dev `StockPrice`

- Debt securities share the collection. 190,675 such rows were left out of the comparison.
- 17,234 rows could not be linked to a symbol through `StockInfo`.
- IBVENTURES has two different prices on 41 days (ordinary and partly paid shares under one symbol).

## Files

| File | Contents |
|---|---|
| `price_mismatch.csv` | Differing prices (header only) |
| `price_missing_in_dev.csv` | 962 rows |
| `price_missing_in_local.csv` | 40,697 rows. Filter `bhavcopy` for `equity_*` to get the local gaps |
| `symbols_only_in_dev.csv` | 196 symbols with their equity date range |
| `corporate_actions_diff.csv` | Every action difference, with both source texts |
| `summary_by_symbol.csv` | Price difference counts per symbol |
| `dev_non_equity_rows.csv`, `dev_conflicting_duplicates.csv` | Dev rows noted above |

`symbols_only_in_local.csv` and `trading_days_missing.csv` are empty.

## Rerun

```bash
DEV_URI='<dev mongo uri>' ../../.env/bin/python compare.py
../../.env/bin/python classify.py <folder for NSE daily files>
```

Both only read from the databases.
