FROM mcr.microsoft.com/playwright/python:v1.49.0-noble
WORKDIR /work
COPY runner/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY demo-app ./demo-app
COPY tests ./tests
COPY pytest.ini .
CMD ["pytest", "tests/e2e", "-q"]
