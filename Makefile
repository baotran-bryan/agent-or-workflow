.PHONY: install eval report test lint clean

install:
	pip install -e '.[dev]'

eval:            ## every design x every case -> results/results.json (stub: results/stub/)
	python -m evals.runner

report:          ## results.json -> table.md, and copies the published table into README
	python -m evals.report

test:            ## the CI gates
	pytest evals -q

lint:
	ruff check src evals

clean:
	rm -rf results/traces results/stub .pytest_cache
