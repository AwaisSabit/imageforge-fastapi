.PHONY: install run test

install:
	pip install -r requirements-dev.txt

run:
	uvicorn app.main:app --reload

test:
	python -m pytest -q
