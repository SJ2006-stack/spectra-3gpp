PY=.venv/bin/python
.PHONY: setup web index serve test eval full verify
setup:
	uv venv --allow-existing --python 3.12
	uv pip install -r requirements.txt
	if [ -z "$$GEMINI_KEY_FILE" ]; then ollama show qwen2.5:3b >/dev/null || ollama pull qwen2.5:3b; fi
	$(MAKE) web
web:
	cd web && npm ci && npm run build
index:
	./start-db.sh
	$(PY) corpus.py
	$(PY) index.py
serve: index
	.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8787
test:
	$(PY) -m pytest -q
eval: full
full: index
	$(PY) -u evaluate.py --retrieval --limit 523
	$(PY) -u evaluate.py --limit 523
	$(PY) v1_report.py
verify:
	$(PY) evaluate.py --replay --retrieval --limit 523
	$(PY) evaluate.py --replay --limit 523
	$(PY) v1_report.py
