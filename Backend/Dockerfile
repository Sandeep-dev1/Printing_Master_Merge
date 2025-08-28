FROM python:3.11-slim

# Install tzdata for time zone data
RUN apt-get update && \
    apt-get install -y tzdata && \
    ln -fs /usr/share/zoneinfo/Asia/Kolkata /etc/localtime && \
    dpkg-reconfigure -f noninteractive tzdata

WORKDIR /app

COPY requirements.txt .

RUN pip install -r requirements.txt

COPY . .

# Set the environment variable
ENV TZ=Asia/Kolkata

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "6009", "--workers", "10"]