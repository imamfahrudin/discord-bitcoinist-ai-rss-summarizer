# Use a lightweight Python base image
FROM python:3.9-slim

# Set the working directory inside the container
WORKDIR /app

# Copy requirements.txt first for caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# This environment variable tells Python to send output directly
# to the console without buffering. This will fix log issues in Portainer!
ENV PYTHONUNBUFFERED=1

# Copy the rest of the application code
COPY . .

# Command to run the application when the container starts
CMD ["python", "app.py"]
