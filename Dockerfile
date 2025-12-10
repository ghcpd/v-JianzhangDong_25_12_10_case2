FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r requirements.txt
# Expose port if running Flask
EXPOSE 5000
CMD ["/bin/bash","-c","./run_test.sh"]
