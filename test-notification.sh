#!/bin/bash
# Quick test script for sending notifications

set -e

USER_ID=${1:-""}

if [ -z "$USER_ID" ]; then
    echo "🧪 Testing push notifications..."
    echo ""
    echo "Running comprehensive test suite..."
    docker compose exec backend python test_push_notification.py
else
    echo "🧪 Sending test notification to user ID: $USER_ID"
    echo ""
    docker compose exec backend python manage.py shell << EOF
from accounts.models import User, Notification

try:
    user = User.objects.get(id=$USER_ID)
    notif = Notification.objects.create(
        recipient=user,
        title="🧪 Test Notification",
        message="This is a test notification sent via shell script",
        level=Notification.INFO,
        push_status=Notification.PUSH_WAITING,
        link="/notifications"
    )
    print(f"✅ Notification created with ID: {notif.id}")
    print(f"   User: {user.username}")
    print(f"   Status: {notif.get_push_status_display()}")
except User.DoesNotExist:
    print(f"❌ User with ID $USER_ID not found")
except Exception as e:
    print(f"❌ Error: {e}")
EOF
fi
