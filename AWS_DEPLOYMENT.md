# AWS Deployment Guide

This guide explains how to deploy the Modern Data Stack Pipeline to AWS.

## Architecture
- **Raw Data:** Amazon S3 (`s3://<your-bucket>/raw/retail/`)
- **Compute/Orchestration:** Amazon EC2 (t2.micro) running Airflow via Docker
- **Data Warehouse:** Amazon RDS (PostgreSQL 13)

## Prerequisites
1. Create an S3 Bucket.
2. Create an RDS PostgreSQL instance (Make sure it is publicly accessible OR accessible from your EC2 instance's security group).
3. Create an IAM User with `AmazonS3FullAccess` (to get an Access Key / Secret Key).

## Deployment Steps

### 1. Upload Raw Data to S3
From your local machine (where you downloaded the Kaggle data):
```bash
# Ensure your local .env has AWS credentials and S3_BUCKET_NAME set
python scripts/upload_to_s3.py
```

### 2. Launch an EC2 Instance
- **AMI:** Amazon Linux 2023
- **Instance Type:** t2.micro (Free Tier)
- **Security Group:** Allow SSH (port 22) and Airflow UI (port 8080) from your IP.

### 3. Copy Project to EC2
Copy your project files to the EC2 instance using SCP (or Git):
```bash
scp -r -i your-key.pem ./modern-data-stack-pipeline ec2-user@<ec2-public-ip>:~/
```

### 4. Run Setup Script on EC2
SSH into the EC2 instance and run the setup script:
```bash
ssh -i your-key.pem ec2-user@<ec2-public-ip>
cd modern-data-stack-pipeline
./scripts/ec2_setup.sh
```

### 5. Start Airflow
Ensure your `.env` file on the EC2 instance has the correct RDS credentials and AWS keys.
```bash
docker compose up -d
```
Access the Airflow UI at `http://<ec2-public-ip>:8080`.

### 6. Configure Airflow AWS Connection
In the Airflow UI, go to **Admin > Connections** and edit `aws_default`:
- **Connection Type:** Amazon Web Services
- **AWS Access Key ID:** <your-key>
- **AWS Secret Access Key:** <your-secret>
- **Extra:** `{"region_name": "us-east-1"}`

You can now trigger the `retail_analytics_pipeline` DAG!
