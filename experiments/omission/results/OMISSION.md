# Row removal check

Each row counts original matching numbers. An alert requests review. A false alarm flags an originally correct answer.

## districts-576

Original requests · 2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf

157 of 576 original questions qualified. Both readers were wrong on 18 and correct on 139.

| Review if flagged by | Caught | False alarms | Retained | Wrong among retained |
| --- | ---: | ---: | ---: | ---: |
| Either removal | 17 | 42 | 98 | 1 |
| Cited row | 17 | 42 | 98 | 1 |
| Next row | 0 | 0 | 157 | 18 |
| First reader | 13 | 10 | 134 | 5 |
| Second reader | 17 | 42 | 98 | 1 |
| One ID | 17 | 46 | 94 | 1 |
| Either or one ID | 17 | 46 | 94 | 1 |

The removal check used 628 more generations than one ID.

| Flagged only by | Errors | Correct answers |
| --- | ---: | ---: |
| Removal | 0 | 0 |
| One ID | 0 | 4 |

### Either removal by question language

| Language | Wrong | Caught | Correct | False alarms |
| --- | ---: | ---: | ---: | ---: |
| cs | 6 | 5 | 66 | 14 |
| en | 12 | 12 | 73 | 28 |

First missed error in ID order · q-eb1577bd0961f620568b179d

First false alarm in ID order · q-0499d1d7b055271a4113df66

### Actual accuracy after removal

- Reader 1 · cited · 144/157 exact · 0 invalid
- Reader 1 · next · 139/157 exact · 0 invalid
- Reader 2 · cited · 114/157 exact · 0 invalid
- Reader 2 · next · 139/157 exact · 0 invalid

## signal-48

Original requests · cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f

14 of 48 original questions qualified. Both readers were wrong on 4 and correct on 10.

| Review if flagged by | Caught | False alarms | Retained | Wrong among retained |
| --- | ---: | ---: | ---: | ---: |
| Either removal | 2 | 1 | 11 | 2 |
| Cited row | 2 | 1 | 11 | 2 |
| Next row | 0 | 0 | 14 | 4 |
| First reader | 2 | 0 | 12 | 2 |
| Second reader | 1 | 1 | 12 | 3 |
| One ID | 4 | 4 | 6 | 0 |
| Either or one ID | 4 | 5 | 5 | 0 |

The removal check used 56 more generations than one ID.

| Flagged only by | Errors | Correct answers |
| --- | ---: | ---: |
| Removal | 0 | 1 |
| One ID | 2 | 4 |

### Either removal by question language

| Language | Wrong | Caught | Correct | False alarms |
| --- | ---: | ---: | ---: | ---: |
| cs | 2 | 1 | 5 | 1 |
| en | 2 | 1 | 5 | 0 |

First missed error in ID order · q-33b25795ea7ec5b7ec1478af

First false alarm in ID order · q-1b35fe92e082a4f927436249

### Actual accuracy after removal

- Reader 1 · cited · 13/14 exact · 0 invalid
- Reader 1 · next · 10/14 exact · 0 invalid
- Reader 2 · cited · 12/14 exact · 1 invalid
- Reader 2 · next · 10/14 exact · 0 invalid

A changed answer can be correct on the shorter table. A stable reply can still be wrong. Inspect the original requests and both modified inputs before acting.
