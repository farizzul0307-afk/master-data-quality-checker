# master-data-quality-checker

A small command line tool that checks a material master CSV for the problems that cause trouble in an ERP such as SAP. Bad master data is one of the most common reasons transactions fail, so this is the kind of check a support or master data person runs before a load.

The sample file `sample_materials.csv` has 60 invented materials with 12 problems planted in it. No real company data is used.

## Try it

```
python mdq.py sample_materials.csv
python mdq.py sample_materials.csv --report issues.csv
python -m unittest -v
```

Needs Python 3.8 or newer and nothing else. The exit code is 1 if any error is found, so it can run before an automated load.

## What it checks

| Rule | Level | Example |
|---|---|---|
| `missing-field` | error | description or plant is empty |
| `id-format` | error | `MAT-0027` instead of `MAT-00027` |
| `duplicate-id` | error | the same ID on two rows |
| `description-length` | error | longer than 40 characters, the SAP material description limit |
| `uom` | error | `meter` or `pcs` instead of `M` or `PC`, with a suggested fix |
| `negative`, `not-a-number` | error | negative stock or weight, text in a number column |
| `similar-description` | warning | `Hex bolt M8x40` and `m8x40 HEX BOLT` of the same type, a possible duplicate material |
| `whitespace` | warning | leading, trailing or double spaces |
| `zero-price` | warning | unit price of 0 |

## Result on the sample file

```
60 rows checked: 10 errors, 4 warnings
```

The tests check that the sample file produces exactly these counts, so a change to a rule that misses or adds a problem fails the tests.

## Limits

It reads one CSV with fixed column names. It does not check values against a real SAP system, valid material types per plant, or numeric precision. The ID pattern and unit list are examples and would be set to match a real company's rules.

MIT License.
