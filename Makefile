PY=$(CURDIR)/spectra-v2/.venv/bin/python
.PHONY: setup verify eval test audit
setup:
	$(MAKE) -C spectra-v2 setup
audit: eval-python
	@echo "AUDIT: score the bundled coherence-bandwidth sample against recorded cells"
	cd spectra-v2 && "$(PY)" review_audit.py
	cd spectra-v2 && "$(PY)" audit_csv.py ../examples/coherence-bandwidth.csv
	cd spectra-v2 && "$(PY)" audit_csv.py docs/synthetic-input.csv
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
test: eval-python
	"$(PY)" -m pytest -q evidence/dependency/test_flat.py
	$(MAKE) -C spectra test PY="$(PY)"
	$(MAKE) -C spectra-v2 test PY="$(PY)"
VERSION ?= v2
# An explicit LIVE=0 always prevents paid inference.
LIVE ?= $(if $(strip $(GEMINI_KEY_FILE)),1,0)
ifneq ($(strip $(GEMINI_KEY_FILE)),)
ifeq ($(filter /%,$(GEMINI_KEY_FILE)),)
export GEMINI_KEY_FILE := $(CURDIR)/$(GEMINI_KEY_FILE)
endif
endif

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
	@echo "ARCHIVE: rescoring the published V2 traces, recorded timings and source audit"
	"$(PY)" spectra-v2/submission_report.py spectra-v2/results
ifeq ($(LIVE),1)
	@test -s "$$GEMINI_KEY_FILE" || (echo 'Provide GEMINI_KEY_FILE for fresh inference.' && exit 1)
	@echo "LIVE: reindexing and running fresh V2 inference with Gemini"
	$(MAKE) -C spectra-v2 full PY="$(EVAL_PY)"
	"$(PY)" spectra-v2/submission_report.py spectra-v2/rerun-523
else ifeq ($(LIVE),0)
	@echo "Archive only. For a new run, set GEMINI_KEY_FILE and run make eval LIVE=1 with Docker running."
else
	$(error LIVE must be 0 or 1)
endif
else ifeq ($(VERSION),v1)
ifeq ($(LIVE),1)
	@test -s "$$GEMINI_KEY_FILE" || (echo 'Provide GEMINI_KEY_FILE for fresh inference.' && exit 1)
	@mkdir rerun-v1 || (echo 'Use a new extraction for a fresh V1 benchmark.' && exit 1)
	cp -R spectra/. rerun-v1/
	$(MAKE) -C rerun-v1 eval PY="$(EVAL_PY)"
else ifeq ($(LIVE),0)
	@echo "ARCHIVE: rescoring V1"
	cd spectra-v2 && "$(PY)" full_stats.py ../spectra/results/answers.jsonl
else
	$(error LIVE must be 0 or 1)
endif
else
	$(error Set VERSION to v1 or v2)
endif
