#!/bin/bash
# Quick fix for Docker DNS issues

echo "🔧 Fixing Docker DNS Configuration"
echo "===================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "⚠️  This script needs sudo privileges"
    echo "Please run: sudo ./fix-docker-dns.sh"
    exit 1
fi

# Backup existing config
if [ -f /etc/docker/daemon.json ]; then
    echo "📋 Backing up existing daemon.json..."
    cp /etc/docker/daemon.json /etc/docker/daemon.json.backup.$(date +%s)
fi

# Create Docker config directory if it doesn't exist
mkdir -p /etc/docker

# Configure Docker DNS
echo "🔧 Configuring Docker DNS (Google DNS)..."
cat > /etc/docker/daemon.json <<EOF
{
  "dns": ["8.8.8.8", "8.8.4.4", "1.1.1.1"]
}
EOF

echo "✅ Docker DNS configuration updated"
echo ""

# Restart Docker
echo "🔄 Restarting Docker daemon..."
systemctl restart docker

# Wait a moment
sleep 2

# Check if Docker is running
if systemctl is-active --quiet docker; then
    echo "✅ Docker daemon restarted successfully"
else
    echo "❌ Docker failed to start. Check logs with: journalctl -u docker.service"
    exit 1
fi

echo ""
echo "🧪 Testing DNS resolution..."

# Test DNS from container
if docker run --rm alpine nslookup registry-1.docker.io > /dev/null 2>&1; then
    echo "✅ DNS resolution working!"
else
    echo "⚠️  DNS resolution still not working"
    echo "   Try connecting to a VPN and run this script again"
    exit 1
fi

echo ""
echo "🎉 Docker DNS fixed!"
echo ""
echo "You can now run:"
echo "  cd /home/soheil/Desktop/projects/gold"
echo "  docker compose up -d --build"
echo ""
