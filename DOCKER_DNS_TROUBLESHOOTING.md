# Docker DNS Troubleshooting

## Issue: "no such host" when pulling images

**Error:**
```
Error response from daemon: failed to resolve reference "docker.io/library/redis:7-alpine":
dial tcp: lookup registry-1.docker.io on 127.0.0.53:53: no such host
```

This means Docker can't resolve Docker Hub's domain name due to DNS issues.

## Quick Fixes

### Fix 1: Restart Docker Service (Fastest)

```bash
# Restart Docker daemon
sudo systemctl restart docker

# Try again
docker compose up -d --build
```

### Fix 2: Check Internet Connection

```bash
# Test if you can reach Docker Hub
ping registry-1.docker.io

# Test DNS resolution
nslookup registry-1.docker.io

# If these fail, check your internet connection or VPN
```

### Fix 3: Configure Docker DNS

Docker might be using systemd-resolved (127.0.0.53) which can have issues.

**Option A: Use Google DNS**

1. Edit Docker daemon config:
   ```bash
   sudo nano /etc/docker/daemon.json
   ```

2. Add DNS settings:
   ```json
   {
     "dns": ["8.8.8.8", "8.8.4.4"]
   }
   ```

3. Restart Docker:
   ```bash
   sudo systemctl restart docker
   ```

**Option B: Use Cloudflare DNS**

```json
{
  "dns": ["1.1.1.1", "1.0.0.1"]
}
```

**Option C: Use Your Router DNS**

```json
{
  "dns": ["192.168.1.1"]
}
```

### Fix 4: Use Alternative DNS in systemd-resolved

```bash
# Edit resolved.conf
sudo nano /etc/systemd/resolved.conf

# Uncomment and set:
DNS=8.8.8.8 8.8.4.4
FallbackDNS=1.1.1.1 1.0.0.1

# Restart
sudo systemctl restart systemd-resolved
sudo systemctl restart docker
```

### Fix 5: Disable IPv6 (if causing issues)

```bash
# Edit Docker daemon config
sudo nano /etc/docker/daemon.json
```

Add:
```json
{
  "dns": ["8.8.8.8", "8.8.4.4"],
  "ipv6": false
}
```

Restart:
```bash
sudo systemctl restart docker
```

### Fix 6: Use VPN (if in restricted region)

If Docker Hub is blocked in your region:

```bash
# Connect to VPN first, then:
sudo systemctl restart docker
docker compose up -d --build
```

### Fix 7: Use Docker Mirror/Proxy

If Docker Hub is slow or blocked, use a mirror:

```bash
sudo nano /etc/docker/daemon.json
```

Add a registry mirror:
```json
{
  "dns": ["8.8.8.8"],
  "registry-mirrors": [
    "https://mirror.gcr.io"
  ]
}
```

Restart:
```bash
sudo systemctl restart docker
```

## Verification

After applying any fix, verify it works:

```bash
# Test DNS resolution
docker run --rm busybox nslookup registry-1.docker.io

# Try pulling an image
docker pull redis:7-alpine

# If successful, start your services
docker compose up -d --build
```

## Complete Example: Apply Google DNS Fix

```bash
# 1. Create/edit Docker daemon config
sudo mkdir -p /etc/docker
echo '{
  "dns": ["8.8.8.8", "8.8.4.4"]
}' | sudo tee /etc/docker/daemon.json

# 2. Restart Docker
sudo systemctl restart docker

# 3. Verify Docker is running
sudo systemctl status docker

# 4. Test DNS
docker run --rm busybox nslookup registry-1.docker.io

# 5. Start your services
cd /home/soheil/Desktop/projects/gold
docker compose up -d --build
```

## Still Not Working?

### Check Docker Daemon Logs

```bash
# Check for errors
sudo journalctl -u docker.service -n 50 --no-pager

# Follow logs in real-time
sudo journalctl -u docker.service -f
```

### Check Network Settings

```bash
# Check if Docker can access internet
docker run --rm alpine ping -c 3 8.8.8.8

# Check DNS from inside container
docker run --rm alpine nslookup google.com
```

### Alternative: Use Iranian/Local Registry

If you're in Iran and Docker Hub is blocked:

```json
{
  "dns": ["8.8.8.8", "8.8.4.4"],
  "registry-mirrors": [
    "https://registry.docker.ir"
  ]
}
```

Or modify your docker-compose.yml to use local registry:

```yaml
services:
  redis:
    image: registry.docker.ir/library/redis:7-alpine
```

## My Recommended Solution for Iran

```bash
# 1. Install and configure DNS
sudo apt update
sudo apt install -y resolvconf

# 2. Add Google DNS
echo "nameserver 8.8.8.8
nameserver 8.8.4.4" | sudo tee -a /etc/resolvconf/resolv.conf.d/head

# 3. Restart resolvconf
sudo systemctl restart resolvconf

# 4. Configure Docker DNS
echo '{
  "dns": ["8.8.8.8", "8.8.4.4", "1.1.1.1"]
}' | sudo tee /etc/docker/daemon.json

# 5. Restart Docker
sudo systemctl restart docker

# 6. Test
docker run --rm alpine ping -c 2 google.com

# 7. Start services
cd /home/soheil/Desktop/projects/gold
docker compose up -d --build
```

## Quick Diagnostic Script

Save this as `check-docker-dns.sh`:

```bash
#!/bin/bash
echo "=== Docker DNS Diagnostic ==="
echo ""
echo "1. Testing system DNS:"
nslookup registry-1.docker.io
echo ""
echo "2. Testing Docker daemon status:"
sudo systemctl status docker --no-pager | head -n 5
echo ""
echo "3. Docker daemon DNS config:"
cat /etc/docker/daemon.json 2>/dev/null || echo "No daemon.json found"
echo ""
echo "4. Testing DNS from container:"
docker run --rm alpine nslookup registry-1.docker.io 2>&1 | head -n 10
echo ""
echo "5. Testing internet from container:"
docker run --rm alpine ping -c 2 8.8.8.8
```

Run it:
```bash
chmod +x check-docker-dns.sh
./check-docker-dns.sh
```

## After Fixing

Once DNS is working:

```bash
# Start your services
docker compose up -d --build

# Check logs
docker compose logs -f

# Verify all services are running
docker compose ps
```

Your services should now pull images and start successfully!
