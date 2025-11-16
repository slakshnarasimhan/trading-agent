FROM python:3.11-slim

WORKDIR /app

# Copy service requirements and install dependencies
COPY services/execution_agent/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY services/execution_agent/ .

# Expose port
EXPOSE 8005

# Run the service
CMD ["python", "app.py"]

