# Docker Compose V2 Update

## Changes Made

All documentation and scripts have been updated to use **Docker Compose V2** syntax (`docker compose` with space instead of `docker-compose` with hyphen).

### Why This Change?

Docker Compose V2 is now the default:
- Installed as a Docker CLI plugin
- Command: `docker compose` (not `docker-compose`)
- Faster and more integrated with Docker
- Active development (V1 is deprecated)

### Updated Files

1. ✅ **[quick-start.sh](quick-start.sh)** - All commands updated
2. ✅ **[test-notification.sh](test-notification.sh)** - All commands updated
3. ✅ **[DOCKER_QUICKSTART.md](DOCKER_QUICKSTART.md)** - All documentation updated
4. ✅ **[PUSH_NOTIFICATION_TESTING_GUIDE.md](PUSH_NOTIFICATION_TESTING_GUIDE.md)** - All documentation updated

### What Stayed the Same

The **filename** `docker-compose.yml` remains with a hyphen - this is correct and required.

## Quick Reference

### Old (V1) vs New (V2) Commands

| Old Command (V1) | New Command (V2) |
|------------------|------------------|
| `docker-compose up` | `docker compose up` |
| `docker-compose down` | `docker compose down` |
| `docker-compose ps` | `docker compose ps` |
| `docker-compose logs` | `docker compose logs` |
| `docker-compose exec` | `docker compose exec` |
| `docker-compose restart` | `docker compose restart` |
| `docker-compose build` | `docker compose build` |

### Usage Examples

```bash
# Start services
docker compose up -d --build

# View logs
docker compose logs -f backend

# Execute command in container
docker compose exec backend python manage.py shell

# Stop services
docker compose down

# Rebuild specific service
docker compose up -d --build backend
```

## Verification

To check which version you have:

```bash
# V2 (plugin)
docker compose version
# Output: Docker Compose version v2.x.x

# V1 (standalone)
docker-compose --version
# Output: docker-compose version 1.x.x
```

## Installation

If you don't have Docker Compose V2:

### Linux
```bash
# Usually comes with Docker Desktop or Docker Engine 20.10+
sudo apt-get update
sudo apt-get install docker-compose-plugin
```

### macOS
```bash
# Included in Docker Desktop for Mac
# Just update Docker Desktop
```

### Verify Installation
```bash
docker compose version
```

## Backward Compatibility

If you need to use the old `docker-compose` command:

1. **Install docker-compose-switch** (creates alias)
   ```bash
   sudo apt-get install docker-compose-switch
   ```

2. **Or create manual alias**
   ```bash
   echo 'alias docker-compose="docker compose"' >> ~/.bashrc
   source ~/.bashrc
   ```

## All Documentation is Now Current

All scripts and documentation in this project now use the correct Docker Compose V2 syntax. You can use any of these commands directly:

```bash
./quick-start.sh
./test-notification.sh
docker compose exec backend python test_push_notification.py
```

Everything should work perfectly with your Docker Compose V2 installation!
