#!/bin/bash
# =============================================================================
# EC2 Setup Script — Modern Data Stack Pipeline
# Target OS: Amazon Linux 2023 (free tier t2.micro)
# =============================================================================

set -e  # Exit on any error

PROJECT_DIR="$HOME/modern-data-stack-pipeline"

echo "============================================="
echo "  EC2 Setup — Modern Data Stack Pipeline"
echo "  OS: Amazon Linux 2023"
echo "============================================="
echo ""

echo "  Step 1: Updating system packages..."
sudo dnf update -y

echo "  Step 2: Installing Docker..."
sudo dnf install -y docker
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -aG docker ec2-user

echo "  Step 3: Installing Docker Compose..."
DOCKER_COMPOSE_VERSION="v2.24.0"
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL "https://github.com/docker/compose/releases/download/${DOCKER_COMPOSE_VERSION}/docker-compose-linux-x86_64" \
    -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

echo "  Step 4: Installing Python 3.11..."
sudo dnf install -y python3.11 python3.11-pip python3.11-devel gcc libpq-devel
sudo alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1
sudo alternatives --set python3 /usr/bin/python3.11

echo "  Step 5: Installing Git..."
sudo dnf install -y git

echo "  Step 6: Setting up project directory..."
if [ ! -d "$PROJECT_DIR" ]; then
    mkdir -p "$PROJECT_DIR"
    echo "  ℹ Created project directory: $PROJECT_DIR"
fi

echo "  Step 7: Installing Python dependencies..."
if [ -f "$PROJECT_DIR/requirements.txt" ]; then
    pip3 install --user -r "$PROJECT_DIR/requirements.txt"
fi

echo "  Step 8: Start Airflow via Docker Compose"
if [ -f "$PROJECT_DIR/docker-compose.yml" ]; then
    cd "$PROJECT_DIR"
    docker compose up -d
    PUBLIC_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "<ec2-public-ip>")
    echo "============================================="
    echo "  Setup Complete!"
    echo "  Airflow UI: http://${PUBLIC_IP}:8080"
    echo "============================================="
else
    echo "  ⚠ docker-compose.yml not found. Copy files and run docker compose up -d manually."
fi
