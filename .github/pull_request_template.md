<!-- One pull request adds one problem folder (`problems/<name>/`), one formalization (`problem.lean`, `problem.py`, or `task.py` + `baseline.py`), or one closing file (`proof.lean`, `disproof.lean`, `counterexample.json`, `witness.json`, `solution.py`). -->

- [ ] `hee check` passes
- [ ] `hee review --base origin/main --author <your-login>` passes
- [ ] Python / optimize problems: `hee run <ID>` verifies the baseline
- [ ] Each AI role declares its harness, model and reasoning effort (or a documented exemption). Pure human work declares `agent: human`.
- For multiple models, identify the primary model when known. Include the reproducible run parameters you can share. [Format and examples](https://halley-lab.github.io/hee/docs/#model-run-disclosure)
