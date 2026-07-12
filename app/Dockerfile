# Start from a small, official Python image.
FROM python:3.11-slim

# All commands below run inside /app in the container.
WORKDIR /app

# Copy the dependency list FIRST (before the rest of the code).
# Docker caches this layer, so if you only change your Python
# code (not requirements.txt), rebuilds are much faster.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Now copy the rest of the application code.
COPY . .

# Tell Docker this container listens on port 8000.
EXPOSE 8000

# The command that runs when the container starts.
# --reload is great for development; remove it for production.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
