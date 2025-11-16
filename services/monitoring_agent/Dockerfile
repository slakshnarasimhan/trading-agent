FROM python:3.11-slim

WORKDIR /app

# Copy service requirements and install dependencies
COPY services/monitoring_agent/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY services/monitoring_agent/ .

# Expose port
EXPOSE 8007

# Run the service
CMD ["python", "app.py"]

