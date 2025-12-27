#!/usr/bin/env python
"""
Test script for Firebase Push Notifications
Usage: python test_push_notification.py
"""

import os
import django
import sys

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', '_base.settings')
django.setup()

from accounts.models import User, FirebaseToken, Notification
from accounts.utils.firebase_service import firebase_service, PushNotificationPayload
from accounts.utils.push_notif import send_push_notif_to_user, send_push_notif_to_token


def test_firebase_initialization():
    """Test 1: Check if Firebase is initialized"""
    print("\n" + "="*60)
    print("TEST 1: Firebase Initialization")
    print("="*60)

    try:
        firebase_service.initialize()
        print("✅ Firebase Admin SDK initialized successfully")
        return True
    except Exception as e:
        print(f"❌ Firebase initialization failed: {e}")
        return False


def test_token_registration():
    """Test 2: Check if there are registered tokens"""
    print("\n" + "="*60)
    print("TEST 2: Firebase Token Registration")
    print("="*60)

    total_tokens = FirebaseToken.objects.count()
    active_tokens = FirebaseToken.objects.filter(active=True).count()

    print(f"Total tokens in database: {total_tokens}")
    print(f"Active tokens: {active_tokens}")

    if active_tokens == 0:
        print("⚠️  No active tokens found!")
        print("   You need to register a device token from your frontend app")
        print("   POST /api/v1/accounts/firebase/ with {token: '...', source: 'web'}")
        return False

    # Show sample tokens
    print("\nSample tokens:")
    for token in FirebaseToken.objects.filter(active=True)[:3]:
        print(f"  - Token: {token.token[:50]}...")
        print(f"    User: {token.user}")
        print(f"    Created: {token.created}")
        print(f"    Native App: {token.native_app}")

    return True


def test_send_to_token(token_string=None):
    """Test 3: Send notification to a specific token"""
    print("\n" + "="*60)
    print("TEST 3: Send Push Notification to Token")
    print("="*60)

    if not token_string:
        # Get first active token
        token_obj = FirebaseToken.objects.filter(active=True).first()
        if not token_obj:
            print("❌ No active tokens found")
            return False
        token_string = token_obj.token

    print(f"Sending to token: {token_string[:50]}...")

    try:
        payload = PushNotificationPayload(
            title="🧪 Test Notification",
            body="This is a test notification from Raastin backend!",
            image=None,
            link="http://localhost:3000/notifications",
            data={
                'test': 'true',
                'timestamp': str(django.utils.timezone.now())
            }
        )

        result = firebase_service.send_to_token(token_string, payload)

        if result:
            print(f"✅ Notification sent successfully!")
            print(f"   Message ID: {result}")
            return True
        else:
            print("❌ Failed to send notification")
            return False

    except Exception as e:
        print(f"❌ Error sending notification: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_send_to_user(user_id=None):
    """Test 4: Send notification to a user (all their devices)"""
    print("\n" + "="*60)
    print("TEST 4: Send Push Notification to User")
    print("="*60)

    if not user_id:
        # Get first user with active tokens
        token_obj = FirebaseToken.objects.filter(active=True).first()
        if not token_obj or not token_obj.user:
            print("❌ No users with active tokens found")
            return False
        user = token_obj.user
    else:
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            print(f"❌ User with ID {user_id} not found")
            return False

    print(f"Sending to user: {user.username} (ID: {user.id})")

    user_tokens = FirebaseToken.objects.filter(user=user, active=True)
    print(f"User has {user_tokens.count()} active token(s)")

    try:
        sent_count = send_push_notif_to_user(
            user=user,
            title="🎉 Test User Notification",
            body=f"Hello {user.username}! This is a test from your Raastin account.",
            link="http://localhost:3000/profile",
            data={
                'user_id': str(user.id),
                'test': 'true'
            }
        )

        print(f"✅ Notification sent to {sent_count} device(s)")
        return sent_count > 0

    except Exception as e:
        print(f"❌ Error sending notification: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_create_notification_with_push():
    """Test 5: Create a Notification object (triggers Celery task)"""
    print("\n" + "="*60)
    print("TEST 5: Create Notification Object (Celery Task)")
    print("="*60)

    # Get first user with active tokens
    token_obj = FirebaseToken.objects.filter(active=True).first()
    if not token_obj or not token_obj.user:
        print("❌ No users with active tokens found")
        return False

    user = token_obj.user
    print(f"Creating notification for user: {user.username}")

    try:
        notif = Notification.objects.create(
            recipient=user,
            title="📬 Test System Notification",
            message="This notification was created through the database and should be sent via Celery worker.",
            level=Notification.INFO,
            push_status=Notification.PUSH_WAITING,
            link="/notifications"
        )

        print(f"✅ Notification created with ID: {notif.id}")
        print(f"   Status: {notif.get_push_status_display()}")
        print(f"   Note: If CELERY_ALWAYS_EAGER=True, it should send immediately")
        print(f"   Otherwise, Celery worker will process it")

        # Check status after a moment
        notif.refresh_from_db()
        print(f"   Updated Status: {notif.get_push_status_display()}")

        return True

    except Exception as e:
        print(f"❌ Error creating notification: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("\n" + "🔥"*30)
    print("   FIREBASE PUSH NOTIFICATION TEST SUITE")
    print("🔥"*30)

    results = []

    # Test 1: Initialize Firebase
    results.append(("Firebase Initialization", test_firebase_initialization()))

    if not results[0][1]:
        print("\n❌ Cannot proceed without Firebase initialization")
        sys.exit(1)

    # Test 2: Check tokens
    results.append(("Token Registration", test_token_registration()))

    if not results[1][1]:
        print("\n⚠️  Cannot test sending without tokens")
        print("   Please register a token from your frontend first")
    else:
        # Test 3: Send to token
        results.append(("Send to Token", test_send_to_token()))

        # Test 4: Send to user
        results.append(("Send to User", test_send_to_user()))

        # Test 5: Create notification object
        results.append(("Create Notification Object", test_create_notification_with_push()))

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")

    total_passed = sum(1 for _, success in results if success)
    print(f"\nTotal: {total_passed}/{len(results)} tests passed")

    if total_passed == len(results):
        print("\n🎉 All tests passed!")
        return 0
    else:
        print("\n⚠️  Some tests failed")
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
