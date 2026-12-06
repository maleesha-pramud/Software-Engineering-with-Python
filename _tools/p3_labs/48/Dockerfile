# Pagebound in a container. Build: docker build -t pagebound .
FROM python:3.13-slim
WORKDIR /app

# Only the app's files (.dockerignore keeps out the database, tests and caches)
COPY . .

# Listen on every network card inside the container, and print logs at once
ENV HOST=0.0.0.0 PYTHONUNBUFFERED=1

# Don't run as root: if someone breaks in, they get very little
RUN useradd --create-home pagebound && chown pagebound /app
USER pagebound

EXPOSE 8000
HEALTHCHECK --interval=10s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["python", "server.py"]
