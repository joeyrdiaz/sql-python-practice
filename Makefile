PY ?= python

.PHONY: setup data test all clean

setup:
	$(PY) -m pip install -r requirements.txt

data:            ## regenerate the synthetic CSVs (seed 42)
	$(PY) -m data.generate

test:
	$(PY) -m pytest -q

all: data test

clean:
	rm -rf .pytest_cache
	find . -name "__pycache__" -type d -not -path "./.venv/*" -exec rm -rf {} +
