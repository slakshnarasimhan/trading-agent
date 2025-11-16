FROM python:3.11-slim

WORKDIR /app

# Copy service requirements and install dependencies
COPY services/signal_generator/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY services/signal_generator/ .

# Expose port
EXPOSE 8003

# Run the service
CMD ["python", "app.py"]

