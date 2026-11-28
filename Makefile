.PHONY: install eval report test lint clean

install:
	pip install -e '.[dev]'

eval:            ## run every design over every case -> results/results.json
	python -m evals.runner

report:          ## results.json -> results/table.md (paste into README)
	python -m evals.report

test:            ## the CI gates
	pytest evals -q

lint:
	ruff check src evals

clean:
	rm -rf results/traces results/results.json results/table.md .pytest_cache
