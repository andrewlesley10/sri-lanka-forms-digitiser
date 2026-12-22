FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-eng tesseract-ocr-sin libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
COPY assets ./assets
COPY .streamlit ./.streamlit
RUN pip install --no-cache-dir -e ".[app]" \
    && useradd --create-home clerk && mkdir /data && chown clerk /data
ENV DIGITISER_DATA=/data STREAMLIT_BROWSER_GATHER_USAGE_STATS=false OMP_THREAD_LIMIT=1
USER clerk
EXPOSE 8501
CMD ["streamlit", "run", "src/digitiser/app/main.py", "--server.address=0.0.0.0", "--server.port=8501"]
