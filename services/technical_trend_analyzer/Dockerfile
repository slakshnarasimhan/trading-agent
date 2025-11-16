FROM python:3.11-slim

WORKDIR /app

# Copy service requirements and install dependencies
COPY services/technical_trend_analyzer/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY services/technical_trend_analyzer/ .

# Expose port
EXPOSE 8002

# Run the service
CMD ["python", "app.py"]

