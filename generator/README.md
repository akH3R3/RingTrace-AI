# Synthetic PS-02 cases

Run `python3.11 -B -m generator.cases --preset submission --output scratch` from the project root to reproduce the three submitted files. Use a fresh directory because files there will be replaced. The generator needs no external inputs. Use `--preset V3 --seed 99081` to change the population and seed.

## Assumptions and sources

- [Official brief](https://buildforbillions.truebalance.net/#problems) and [starter kit](https://buildforbillions.truebalance.net/starter-kit.zip) define the 11 fields, allowed channels, 90-day span, ticket range, and 2–10% challenge prevalence. The sample motivates payout convergence and changed identities on a shared phone. We chose 5% as a challenge setting. It is not an estimate for Indian borrowers.
- [Data For India on phone access](https://www.dataforindia.com/comm-tech/) describes family phone sharing in India. To stress that ambiguity we include household groups with a common surname, unrelated users on community devices and bursts at service desks. Their sizes and timing are experimental design choices. The source does not estimate loan application frequencies.
- [IBM AMLSim graph generator](https://github.com/IBM/AMLSim/blob/master/scripts/transaction_graph_generator.py) illustrates multi-account graph patterns including fan-in. We independently constructed alternating chains and overlapping triangles on application identifiers. The simulator is methodological inspiration only. No code or data was imported.
- [NPCI UPI statistics](https://www.npci.org.in/product/upi/product-statistics) provide aggregate payment context. These aggregates cannot identify loan-level risk or ticket distributions. Synthetic names, PIN choices, format-only IFSCs, channel weights, ticket weights, DOB ranges and reuse schedules are explicit stress assumptions in cases.py. No customer records are used. These settings still need empirical support before claiming realism.

## Mechanisms and limitations

A group receives its identity and ring status before row emission. Unrelated customers and ring members draw from common pools. Payout and IFSC are generated as a pair. Opaque identifiers and application IDs use the same random 20-hex format. CSVs are independently shuffled. Return visits and SIM replacements retain an underlying person. Fraud families share payout infrastructure, rotate SIMs or devices, vary identities, or coordinate over a chain. The exact presets are in PRESETS and ATTACKS.

A 57-day start range leaves room for follow-up visits. Time offsets, local PIN reuse, repeated profile patterns and name edits can still reveal generator conventions. Separate seeds reduce direct overlap but cannot eliminate common simulator bias. Do not train on case exports. Tags stay in memory for reporting. V1–V5 have already been scored.
