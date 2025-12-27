#!/bin/bash
# Apply DNS fix (run as root or with sudo)

echo "🔧 Applying Docker DNS Fix"
echo "==========================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "❌ Please run as root:"
    echo "   sudo bash apply-dns-fix.sh"
    exit 1
fi

# Backup existing config
if [ -f /etc/docker/daemon.json ]; then
    echo "📋 Backing up existing daemon.json..."
    cp /etc/docker/daemon.json /etc/docker/daemon.json.backup.$(date +%s)
fi

# Create directory
mkdir -p /etc/docker

# Write DNS config
echo '📝 Writing DNS configuration...'
cat > /etc/docker/daemon.json <<'EOF'
{
  "dns": ["8.8.8.8", "8.8.4.4", "1.1.1.1"]
}
EOF

echo "✅ DNS configuration written to /etc/docker/daemon.json"
echo ""
cat /etc/docker/daemon.json
echo ""

# Restart Docker
echo "🔄 Restarting Docker..."
systemctl restart docker

# Wait
sleep 3

# Check status
if systemctl is-active --quiet docker; then
    echo "✅ Docker is running"
else
    echo "❌ Docker failed to start"
    echo "Check logs: journalctl -u docker.service -n 50"
    exit 1
fi

echo ""
echo "🧪 Testing DNS..."

# Test DNS
if timeout 10 docker run --rm alpine nslookup registry-1.docker.io > /dev/null 2>&1; then
    echo "✅ DNS is working!"
    echo ""
    echo "🎉 You can now start your services:"
    echo "   cd /home/soheil/Desktop/projects/gold"
    echo "   ./quick-start.sh"
else
    echo "⚠️  DNS test failed"
    echo ""
    echo "Try these steps:"
    echo "1. Check if you're connected to internet: ping 8.8.8.8"
    echo "2. If behind firewall/in Iran, connect to VPN first"
    echo "3. Check Docker logs: journalctl -u docker.service"
fi
