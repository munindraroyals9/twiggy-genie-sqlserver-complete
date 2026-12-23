FROM python:3.12-slim

WORKDIR /app

COPY mcp_server/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY mcp_server/server.py .

ENV PYTHONUNBUFFERED=1

CMD ["python", "server.py"]