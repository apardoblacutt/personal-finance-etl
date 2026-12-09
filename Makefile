PY ?= python3

.PHONY: install demo data etl review watch dashboard test lint

install:            ## install requirements
	$(PY) -m pip install -q -r requirements-dev.txt

demo: install data etl dashboard   ## synthetic statements -> ETL -> dashboard

data:               ## generate synthetic statements for the fictional banks
	$(PY) -m synthetic.generate

etl:                ## parse, deduplicate, classify, load into data/finance.sqlite
	$(PY) -m finance etl

review:             ## transactions that need a new rule
	$(PY) -m finance review

watch:              ## re-run the ETL whenever a statement or a rule changes
	$(PY) -m finance watch

dashboard:          ## open the dashboard at http://localhost:8501
	$(PY) -m streamlit run streamlit_app.py

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check .
