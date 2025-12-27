# Docker Quick Start Guide

## Prerequisites

1. **Firebase Credentials**
   ```bash
   # Get serviceAccountKey.json from Firebase Console
   # Then encode it:
   base64 -w 0 serviceAccountKey.json > firebase_credentials_base64.txt
   ```

2. **Docker & Docker Compose**
   - Docker 20.10+
   - Docker Compose 2.0+

## Quick Start (3 Commands)

```bash
# 1. Start all services
./quick-start.sh

# 2. Run test suite
docker compose exec backend python test_push_notification.py

# 3. View logs
docker compose logs -f backend celery-worker
```

## Manual Start

```bash
# Build and start
docker compose up -d --build

# Run migrations (first time only)
docker compose exec backend python manage.py migrate

# Create superuser (first time only)
docker compose exec backend python manage.py createsuperuser

# Check status
docker compose ps
```

## Testing Push Notifications

### Method 1: Test Script (Easiest)
```bash
docker compose exec backend python test_push_notification.py
```

### Method 2: Django Shell
```bash
docker compose exec backend python manage.py shell
```

```python
from accounts.models import User, FirebaseToken
from accounts.utils.push_notif import send_push_notif_to_user

# Get first user with token
token = FirebaseToken.objects.filter(active=True).first()
user = token.user

# Send test notification
send_push_notif_to_user(
    user=user,
    title="Test Notification",
    body="Hello from Django shell!",
    link="http://localhost:3000"
)
```

### Method 3: Create Notification Object
```bash
docker compose exec backend python manage.py shell
```

```python
from accounts.models import User, Notification

user = User.objects.first()
Notification.objects.create(
    recipient=user,
    title="Async Test",
    message="This will be sent via Celery",
    level=Notification.INFO,
    push_status=Notification.PUSH_WAITING
)
```

## Frontend Integration

### Register Token Endpoint

**POST** `http://localhost:8000/api/v1/accounts/firebase/`

```json
{
  "token": "fcm_device_token_here",
  "source": "web"
}
```

Headers:
```
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json
```

### JavaScript Example

```javascript
import { getMessaging, getToken } from 'firebase/messaging';

const messaging = getMessaging();
const token = await getToken(messaging, {
  vapidKey: 'YOUR_VAPID_KEY'
});

// Register with backend
await fetch('http://localhost:8000/api/v1/accounts/firebase/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${yourJWTToken}`
  },
  body: JSON.stringify({ token, source: 'web' })
});
```

## Service URLs

| Service | URL | Credentials |
|---------|-----|-------------|
| Backend API | http://localhost:8000 | - |
| API Docs | http://localhost:8000/swagger/ | - |
| RabbitMQ UI | http://localhost:15672 | guest/guest |
| PostgreSQL | localhost:5432 | postgres/postgres |
| Redis | localhost:6379 | - |

## Useful Commands

```bash
# View logs
docker compose logs -f backend
docker compose logs -f celery-worker
docker compose logs celery-worker | grep -i notification

# Check service status
docker compose ps

# Restart a service
docker compose restart backend
docker compose restart celery-worker

# Run Django commands
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py shell
docker compose exec backend python manage.py createsuperuser

# Access database
docker compose exec db psql -U postgres -d exchange_core

# Access Redis
docker compose exec redis redis-cli

# Check active tokens
docker compose exec backend python manage.py shell -c "
from accounts.models import FirebaseToken
print(f'Active tokens: {FirebaseToken.objects.filter(active=True).count()}')
"

# Stop all services
docker compose down

# Stop and remove volumes (clean slate)
docker compose down -v
```

## Troubleshooting

### Firebase Initialization Error
```bash
# Check if credentials exist
ls -la firebase_credentials_base64.txt

# Check backend logs
docker compose logs backend | grep -i firebase
```

### No Tokens Found
```bash
# Check database
docker compose exec backend python manage.py shell -c "
from accounts.models import FirebaseToken
print(FirebaseToken.objects.all().count())
"

# Make sure frontend registered token via POST /api/v1/accounts/firebase/
```

### Celery Not Processing
```bash
# Check Celery worker logs
docker compose logs celery-worker

# Check RabbitMQ queues
# Visit http://localhost:15672

# Restart Celery
docker compose restart celery-worker
```

### Backend Not Starting
```bash
# Check logs
docker compose logs backend

# Check database connection
docker compose exec backend python manage.py check

# Rebuild
docker compose up -d --build --force-recreate backend
```

## Complete End-to-End Test

1. **Start Backend**
   ```bash
   ./quick-start.sh
   ```

2. **Verify Firebase Initialized**
   ```bash
   docker compose logs backend | grep "Firebase Admin SDK initialized"
   ```

3. **Register Token from Frontend**
   - Open browser to http://localhost:3000
   - Allow notifications when prompted
   - Token should auto-register via API call

4. **Verify Token Registered**
   ```bash
   docker compose exec backend python manage.py shell -c "
   from accounts.models import FirebaseToken
   print(f'Tokens: {FirebaseToken.objects.filter(active=True).count()}')
   "
   ```

5. **Send Test Notification**
   ```bash
   docker compose exec backend python test_push_notification.py
   ```

6. **Check Frontend**
   - Should see browser notification popup
   - Check browser console for notification received

## Full Documentation

See [PUSH_NOTIFICATION_TESTING_GUIDE.md](PUSH_NOTIFICATION_TESTING_GUIDE.md) for complete details.

## Support

1. Check logs: `docker compose logs backend celery-worker`
2. Run tests: `docker compose exec backend python test_push_notification.py`
3. Check Firebase Console for errors/quota
4. Verify CORS settings in `.env.development`
