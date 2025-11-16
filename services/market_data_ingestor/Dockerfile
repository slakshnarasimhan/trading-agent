FROM python:3.11-slim

WORKDIR /app

# Copy schemas first
COPY schemas /app/schemas

# Copy service requirements and install dependencies
COPY services/market_data_ingestor/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY services/market_data_ingestor/ .

# Expose port
EXPOSE 8001

# Run the service
CMD ["python", "app.py"]

