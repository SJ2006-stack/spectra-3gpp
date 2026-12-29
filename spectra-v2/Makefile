PY=.venv/bin/python
.PHONY: setup web index serve demo test eval full verify fresh
setup: setup-python web
.PHONY: setup-python
setup-python:
	@if command -v uv >/dev/null 2>&1; then \
		uv venv --allow-existing --python 3.12 .venv; \
		uv pip install --python .venv/bin/python -r requirements.txt; \
	else \
		python3.12 -m venv .venv; \
		.venv/bin/python -m pip install -r requirements.txt; \
	fi
web:
	cd web && npm ci && npm run build
index:
	./start-db.sh
	$(PY) corpus.py
	$(PY) index.py
serve: index
	.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8788
demo:
	SPECTRA_RECORDED=1 .venv/bin/uvicorn app:app --host 127.0.0.1 --port 8788
test:
	$(PY) -m pytest -q
eval: COUNT=245
full: COUNT=523
eval full:
	@mkdir rerun-$(COUNT) || (echo 'Move the existing rerun-$(COUNT) directory to preserve it before starting a fresh benchmark.' && exit 1)
	$(MAKE) index
	SPECTRA_RESULTS=rerun-$(COUNT) $(PY) -u evaluate.py --retrieval --limit 523
	SPECTRA_RESULTS=rerun-$(COUNT) $(PY) -u evaluate.py --limit $(COUNT)
	$(PY) paired_retrieval.py rerun-$(COUNT)
	SPECTRA_RESULTS=rerun-$(COUNT) SPECTRA_AUDIT_DIR=rerun-$(COUNT) $(PY) ablate_cells.py
verify:
	cd frozen && shasum -a 256 -c SHA256SUMS
	SPECTRA_RESULTS=frozen $(PY) evaluate.py --replay --retrieval --limit 523
	SPECTRA_RESULTS=frozen $(PY) evaluate.py --replay --limit 245
	$(PY) paired_retrieval.py frozen
	$(PY) ablate_cells.py --replay
	$(PY) checkpoint_profile.py
	$(PY) answer_pairs.py
	$(PY) changed_context.py
	$(PY) visible_report.py --recorded
	$(PY) -m pytest -q test_proof.py test_review.py test_release.py test_graph_audit.py test_checkpoint_profile.py test_answer_pairs.py test_changed_context.py test_trial_resolver.py

.PHONY: offline audit live-audit
offline: web
	$(PY) offline.py
	$(PY) static_bundle.py
audit:
	$(PY) graph_audit.py
live-audit: index
	mkdir -p rerun-audit
	SPECTRA_AUDIT_DIR=rerun-audit $(PY) replay_wins.py
	SPECTRA_AUDIT_DIR=rerun-audit $(PY) ablate_cells.py

.PHONY: project profile-projection serve-projection
project:
	$(PY) export_projection.py
profile-projection:
	$(PY) projection_trial.py
serve-projection:
	SPECTRA_PROJECTION=1 .venv/bin/uvicorn app:app --host 127.0.0.1 --port 8788

.PHONY: verify-editions
verify-editions:
	$(PY) ../evidence/release-test/verify.py
	$(PY) -m unittest discover -s ../evidence/release-test
