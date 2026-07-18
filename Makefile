install:
	python -m pip install -e .
sample:
	python -m commercepulse.pipeline --profile sample --output data/sample
full:
	python -m commercepulse.pipeline --profile full --output data/full --persist-raw
test:
	pytest
app:
	streamlit run app/streamlit_app.py

