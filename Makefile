PYTHON ?= python3

.PHONY: install index serve dashboard eval test

install:
	$(PYTHON) -m pip install -r requirements.txt

index:
	$(PYTHON) -m rag.ingest

serve:
	$(PYTHON) -m uvicorn app.api:app --host 0.0.0.0 --port 8123

dashboard:
	$(PYTHON) -m streamlit run app/dashboard.py

eval:
	$(PYTHON) -m eval.run_eval

test:
	$(PYTHON) -m pytest
