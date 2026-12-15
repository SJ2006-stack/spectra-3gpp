PY=$(CURDIR)/spectra-v2/.venv/bin/python
.PHONY: setup verify eval test
setup:
	$(MAKE) -C spectra-v2 setup
verify:
	"$(PY)" evidence/dependency/run.py --replay
	$(MAKE) -C spectra-v2 verify-editions
	"$(PY)" evidence/check.py
	cd spectra-v2 && shasum -a 256 -c ../ambiguity/step3/frozen.sha256
	"$(PY)" ambiguity/score_step3.py ambiguity/step3/graph.jsonl ambiguity/step3/flat.jsonl
	cd spectra-v2 && "$(PY)" batch_stress.py && "$(PY)" ambiguity.py
	cd spectra-v2 && SPECTRA_RESULTS=results "$(PY)" evaluate.py --replay --limit 523
	$(MAKE) -C spectra verify PY="$(PY)"
	$(MAKE) -C spectra-v2 verify PY="$(PY)"
	cd spectra-v2 && "$(PY)" full_stats.py ../spectra/results/answers.jsonl
	cd spectra-v2 && "$(PY)" full_stats.py results/answers.jsonl | diff -u docs/v2-complete.json -
test:
	"$(PY)" -m pytest -q evidence/dependency/test_flat.py
	$(MAKE) -C spectra test PY="$(PY)"
	$(MAKE) -C spectra-v2 test PY="$(PY)"
VERSION ?= v2
EVAL_PY = $(PY)
ifeq ($(origin PY),file)
EVAL_PY = ../spectra-v2/.venv/bin/python
eval: eval-python
.PHONY: eval-python
eval-python:
	$(MAKE) -C spectra-v2 setup-python
endif
eval:
ifeq ($(VERSION),v2)
	$(MAKE) -C spectra-v2 full PY="$(EVAL_PY)"
else ifeq ($(VERSION),v1)
	@mkdir rerun-v1 || (echo 'Use a new extraction for a fresh V1 benchmark.' && exit 1)
	cp -R spectra/. rerun-v1/
	$(MAKE) -C rerun-v1 eval PY="$(EVAL_PY)"
else
	$(error Set VERSION to v1 or v2)
endif
