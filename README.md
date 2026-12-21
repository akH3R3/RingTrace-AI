# RingTrace AI · PS-02 One Person, Many Phones

RingTrace ranks synthetic loan applications and identifies groups for analyst review. The command line and [analyst console](dashboard/README.md) share the same Phase 5C detector. All processing runs locally on CPU with Python 3.11 and its standard library (PSF license). No downloaded packages, network calls, model weights or training steps are required.

## Run from the repository root

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install --disable-pip-version-check --no-index -r requirements.txt
python run.py --input testcases/applications.csv --output scores.csv
python -B -m dashboard.server
```

Visit [the console](http://127.0.0.1:8765/) and use Ctrl+C to stop it. For the official check, run `python /path/to/bfb_checker.py --problem PS-02 --repo . --run` with the checker from the [starter kit](https://buildforbillions.truebalance.net/starter-kit.zip). Add `--sample` for the starter data.

## How it works

1. Read the eleven official fields, preserve opaque identifiers and order by timestamp. Score equal-time applications before inserting that batch into history.
2. Use recurring device, SIM and payout identifiers, short paths, similar profiles and timing. Discount stable retries. A shared phone alone can be a legitimate service desk.
3. Emit one row per application, sorted by ID, with a risk score and optional ring ID. Review groups can use later observations. They never revise an earlier score. An ambiguous proposal cannot join two established groups.

Use `--evidence evidence.jsonl` for decision explanations and prior application IDs. Supply separate input and output paths. Scores rank evidence. The console flags scores strictly above 0.54 for human review. The checker separately calculates a threshold from labelled negatives for each file.

## Evidence and attribution

Read [internal results and failure cases](report/results.md), [simulation sources and assumptions](generator/README.md) and [case families](testcases/README.md). Generate a fresh copy with `python -m generator.cases --output scratch`. Only the checker needs labels. Use synthetic applications exclusively. No customer data or third-party datasets are bundled.

The Build for Billions PS-02 kit supplies the interface and evaluation method. The local interface uses native browser APIs. ChatGPT and Codex assisted with design, implementation, synthetic scenarios, testing and documentation.

## Judging materials

Read the [technical memo](report/memo.pdf), [presentation](report/deck.pdf) and [architecture diagrams](report/architecture.pdf). The [family omission results](report/phase8-holdout.csv) compare the experimental logistic model with fixed graph rules on new synthetic files. Phase 5C uses no learned weights.
