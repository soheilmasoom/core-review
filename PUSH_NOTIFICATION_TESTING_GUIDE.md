# Push Notification Testing Guide

Complete guide for testing Firebase push notifications with Docker Compose.

## Prerequisites

1. **Firebase Project Setup**
   - Go to [Firebase Console](https://console.firebase.google.com/)
   - Create/select your project
   - Download `serviceAccountKey.json`:
     - Project Settings → Service Accounts → Generate New Private Key

2. **Encode Firebase Credentials**
   ```bash
   # Convert your serviceAccountKey.json to base64
   base64 -w 0 serviceAccountKey.json > firebase_credentials_base64.txt
   ```

3. **Get Web Push Certificate (VAPID Key)**
   - Firebase Console → Project Settings → Cloud Messaging
   - Under "Web Push certificates", generate a key pair
   - Copy the "Key pair" value (you'll need this for frontend)

## Backend Setup

### Step 1: Prepare Environment

1. Make sure `firebase_credentials_base64.txt` exists in project root
2. Update `.env.development` if needed (already configured for Docker)

### Step 2: Start Services with Docker Compose

```bash
# Build and start all services
docker compose up --build

# Or run in background
docker compose up -d --build
```

This will start:
- PostgreSQL (port 5432)
- Redis (port 6379)
- RabbitMQ (port 5672, management UI at http://localhost:15672)
- Django Backend (port 8000)
- Celery Worker (for async tasks including push notifications)
- Celery Beat (for scheduled tasks)

### Step 3: Create Superuser (First Time Only)

```bash
# Run migrations and create superuser
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser

# Or create a test user via shell
docker compose exec backend python manage.py shell
```

In the shell:
```python
from accounts.models import User
user = User.objects.create_user(
    username='testuser',
    email='test@example.com',
    password='testpass123',
    phone='09123456789'
)
print(f"User created: {user.id}")
```

### Step 4: Verify Backend is Running

```bash
# Check backend health
curl http://localhost:8000/api/v1/health/

# Check if Firebase initialized
docker compose logs backend | grep -i firebase
# Should see: "Firebase Admin SDK initialized successfully"
```

## Frontend Setup

### Option 1: Web Application (React/Next.js)

Create a `docker-compose.frontend.yml` file in your frontend project:

```yaml
version: '3.8'

services:
  frontend:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
      - NEXT_PUBLIC_FIREBASE_API_KEY=your_api_key
      - NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
      - NEXT_PUBLIC_FIREBASE_PROJECT_ID=your-project-id
      - NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your-project.appspot.com
      - NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
      - NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id
      - NEXT_PUBLIC_FIREBASE_VAPID_KEY=your_vapid_key
    volumes:
      - .:/app
      - /app/node_modules
```

### Frontend Firebase Integration Code

Create `lib/firebase.js`:

```javascript
import { initializeApp } from 'firebase/app';
import { getMessaging, getToken, onMessage } from 'firebase/messaging';

const firebaseConfig = {
  apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
  authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
  projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
  storageBucket: process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,
  appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID,
};

const app = initializeApp(firebaseConfig);
const messaging = getMessaging(app);

export async function requestNotificationPermission() {
  try {
    const permission = await Notification.requestPermission();

    if (permission === 'granted') {
      const token = await getToken(messaging, {
        vapidKey: process.env.NEXT_PUBLIC_FIREBASE_VAPID_KEY
      });

      console.log('FCM Token:', token);

      // Register token with backend
      const authToken = localStorage.getItem('access_token'); // Your JWT token

      await fetch('http://localhost:8000/api/v1/accounts/firebase/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify({
          token: token,
          source: 'web'
        })
      });

      console.log('Token registered with backend');
      return token;
    } else {
      console.log('Notification permission denied');
      return null;
    }
  } catch (error) {
    console.error('Error getting notification permission:', error);
    return null;
  }
}

export function listenForMessages() {
  onMessage(messaging, (payload) => {
    console.log('Message received:', payload);

    // Show notification
    if (Notification.permission === 'granted') {
      new Notification(payload.notification.title, {
        body: payload.notification.body,
        icon: payload.notification.image,
        data: payload.data
      });
    }
  });
}

export { messaging };
```

Create `public/firebase-messaging-sw.js` (Service Worker):

```javascript
importScripts('https://www.gstatic.com/firebasejs/9.0.0/firebase-app-compat.js');
importScripts('https://www.gstatic.com/firebasejs/9.0.0/firebase-messaging-compat.js');

firebase.initializeApp({
  apiKey: "your_api_key",
  authDomain: "your-project.firebaseapp.com",
  projectId: "your-project-id",
  storageBucket: "your-project.appspot.com",
  messagingSenderId: "your_sender_id",
  appId: "your_app_id"
});

const messaging = firebase.messaging();

messaging.onBackgroundMessage((payload) => {
  console.log('Background message received:', payload);

  const notificationTitle = payload.notification.title;
  const notificationOptions = {
    body: payload.notification.body,
    icon: payload.notification.image || '/icon.png',
  };

  self.registration.showNotification(notificationTitle, notificationOptions);
});
```

## Testing Push Notifications

### Method 1: Using Test Script (Recommended)

```bash
# Run the comprehensive test suite
docker compose exec backend python test_push_notification.py
```

This will test:
1. ✅ Firebase initialization
2. ✅ Token registration check
3. ✅ Send to specific token
4. ✅ Send to user (all devices)
5. ✅ Create notification object (Celery task)

### Method 2: Using Django Shell

```bash
docker compose exec backend python manage.py shell
```

```python
# Test 1: Check Firebase initialization
from accounts.utils.firebase_service import firebase_service
firebase_service.initialize()

# Test 2: List all tokens
from accounts.models import FirebaseToken
tokens = FirebaseToken.objects.filter(active=True)
print(f"Active tokens: {tokens.count()}")
for token in tokens:
    print(f"Token: {token.token[:50]}... User: {token.user}")

# Test 3: Send test notification to first token
from accounts.utils.firebase_service import PushNotificationPayload
token = tokens.first()
payload = PushNotificationPayload(
    title="Test from Shell",
    body="This is a test notification!",
    link="http://localhost:3000"
)
result = firebase_service.send_to_token(token.token, payload)
print(f"Result: {result}")

# Test 4: Send to user
from accounts.models import User
from accounts.utils.push_notif import send_push_notif_to_user
user = User.objects.first()
send_push_notif_to_user(
    user=user,
    title="Hello!",
    body="Test notification to user",
    link="http://localhost:3000/notifications"
)

# Test 5: Create notification (triggers Celery)
from accounts.models import Notification
notif = Notification.objects.create(
    recipient=user,
    title="Celery Test",
    message="This should be sent via Celery worker",
    level=Notification.INFO,
    push_status=Notification.PUSH_WAITING
)
print(f"Notification ID: {notif.id}")
```

### Method 3: Using Management Command

Create a custom management command for easy testing:

```bash
# Send test notification to a user
docker compose exec backend python manage.py shell -c "
from accounts.models import User, Notification
user = User.objects.first()
Notification.objects.create(
    recipient=user,
    title='Test Notification',
    message='Testing push notification system',
    level='info',
    push_status='waiting'
)
print('✅ Test notification created')
"
```

### Method 4: Using API Endpoint

```bash
# First, login and get JWT token
TOKEN=$(curl -X POST http://localhost:8000/api/v1/accounts/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"testpass123"}' \
  | jq -r '.access')

# Register FCM token (from your frontend)
curl -X POST http://localhost:8000/api/v1/accounts/firebase/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "token": "YOUR_FCM_TOKEN_FROM_FRONTEND",
    "source": "web"
  }'

# Trigger a notification (if you have permission)
# This depends on your notification creation endpoint
```

## Complete End-to-End Test Flow

### 1. Start Backend

```bash
cd /home/soheil/Desktop/projects/gold
docker compose up -d
docker compose logs -f backend
```

Wait until you see: `Firebase Admin SDK initialized successfully`

### 2. Start Frontend

```bash
cd /path/to/your/frontend
npm install
npm run dev
# Or with Docker: docker compose -f docker-compose.frontend.yml up
```

### 3. Register Device Token

Open your frontend in browser:
1. Open browser console (F12)
2. Navigate to your app at http://localhost:3000
3. When prompted, allow notifications
4. Check console for "Token registered with backend"

### 4. Verify Token in Backend

```bash
docker compose exec backend python manage.py shell -c "
from accounts.models import FirebaseToken
print(f'Active tokens: {FirebaseToken.objects.filter(active=True).count()}')
"
```

### 5. Send Test Notification

```bash
docker compose exec backend python test_push_notification.py
```

### 6. Check Frontend

You should see:
- Browser notification popup (if app is in background)
- In-app notification (if app is in foreground and you have onMessage handler)

## Troubleshooting

### No Tokens Registered

**Problem**: Test shows "No active tokens found"

**Solution**:
1. Make sure frontend is running
2. Check browser console for errors
3. Verify VAPID key is correct
4. Check CORS settings in backend
5. Make sure user is authenticated

### Firebase Initialization Failed

**Problem**: "Firebase credentials not found"

**Solution**:
```bash
# Check if credentials file exists
ls -la firebase_credentials_base64.txt

# Re-encode if needed
base64 -w 0 serviceAccountKey.json > firebase_credentials_base64.txt

# Restart backend
docker compose restart backend
```

### Notification Not Received

**Problem**: Notification sent but not received in frontend

**Solution**:
1. Check browser notification permissions
2. Check service worker is registered: `navigator.serviceWorker.ready`
3. Check token is still valid in Firebase Console
4. Check backend logs: `docker compose logs backend | grep -i "notification"`
5. Check Celery logs: `docker compose logs celery-worker`

### CORS Errors

**Problem**: Frontend can't connect to backend

**Solution**:
Update `.env.development`:
```bash
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001
```

Restart backend:
```bash
docker compose restart backend
```

## Monitoring

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f celery-worker
docker compose logs -f celery-beat

# Search for specific terms
docker compose logs | grep -i "firebase"
docker compose logs | grep -i "notification"
```

### Check Service Status

```bash
docker compose ps
```

### Access RabbitMQ Management UI

Open http://localhost:15672
- Username: guest
- Password: guest

Check queues: `notif-manager` queue should show messages being processed

### Check Redis

```bash
docker compose exec redis redis-cli

# Check FCM cache
KEYS fcm:*

# Check notification data
KEYS *notification*
```

## Cleanup

```bash
# Stop all services
docker compose down

# Stop and remove volumes (clean slate)
docker compose down -v

# Remove images
docker compose down --rmi all
```

## Production Considerations

Before deploying to production:

1. **Environment Variables**
   - Use proper `.env.production` file
   - Never commit Firebase credentials to git
   - Use secrets management (AWS Secrets Manager, etc.)

2. **Security**
   - Enable HTTPS
   - Set proper CORS origins
   - Use secure session cookies
   - Rotate Firebase service account keys regularly

3. **Performance**
   - Use Gunicorn with multiple workers
   - Configure Celery concurrency
   - Set up Redis persistence
   - Monitor RabbitMQ queue sizes

4. **Monitoring**
   - Set up Sentry for error tracking
   - Monitor Firebase quota usage
   - Set up alerts for failed notifications
   - Track token invalidation rates

## Support

For issues:
1. Check backend logs: `docker compose logs backend`
2. Check Celery logs: `docker compose logs celery-worker`
3. Run test suite: `docker compose exec backend python test_push_notification.py`
4. Check Firebase Console for quota/error logs
