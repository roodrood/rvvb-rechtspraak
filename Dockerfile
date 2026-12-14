FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir 'psycopg[binary]>=3.2,<4' 'streamlit>=1.45,<2'
COPY scraper.py rag.py importeer.py zoeken.py ./
CMD ["streamlit","run","zoeken.py","--server.address=0.0.0.0","--browser.gatherUsageStats=false"]
