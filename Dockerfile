FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py tu_vung.csv ./
CMD ["python", "server.py", "--http"]
