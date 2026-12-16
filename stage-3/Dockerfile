FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py ./
COPY static/ ./static/
COPY tests/ ./tests/

ENV PORT=8080
EXPOSE 8080

HEALTHCHECK --interval=2s --timeout=2s --start-period=5s --retries=30 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','8080'), timeout=2)"

CMD ["python", "server.py"]
