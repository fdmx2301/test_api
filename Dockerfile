FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt requirements-test.txt ./

COPY setup.py .
RUN pip install --no-cache-dir -e ".[test]"

COPY . .

ENV PYTHONPATH=/app

CMD ["api"]