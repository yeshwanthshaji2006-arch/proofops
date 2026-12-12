install:
	pip install -r requirements.txt
test:
	python -m pytest -q
demo:
	uvicorn dashboard.server:app --port 8000
