#!/bin/bash
# Quick Start Script for Raastin Push Notification Testing

set -e

echo "🚀 Raastin Push Notification Quick Start"
echo "=========================================="
echo ""

# Check if firebase credentials exist
if [ ! -f "firebase_credentials_base64.txt" ]; then
    echo "❌ Error: firebase_credentials_base64.txt not found!"
    echo ""
    echo "Please create it first:"
    echo "  1. Download serviceAccountKey.json from Firebase Console"
    echo "  2. Run: base64 -w 0 serviceAccountKey.json > firebase_credentials_base64.txt"
    echo ""
    exit 1
fi

echo "✅ Firebase credentials found"
echo ""

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "📝 Creating .env from .env.development..."
    ln -s .env.development .env
fi

echo "🐳 Starting Docker services..."
echo ""

# Build and start services
docker compose up -d --build

echo ""
echo "⏳ Waiting for services to be healthy..."
echo ""

# Wait for database
echo "  ⏳ Waiting for PostgreSQL..."
until docker compose exec -T db pg_isready -U postgres > /dev/null 2>&1; do
    sleep 1
done
echo "  ✅ PostgreSQL ready"

# Wait for Redis
echo "  ⏳ Waiting for Redis..."
until docker compose exec -T redis redis-cli ping > /dev/null 2>&1; do
    sleep 1
done
echo "  ✅ Redis ready"

# Wait for RabbitMQ
echo "  ⏳ Waiting for RabbitMQ..."
until docker compose exec -T rabbitmq rabbitmq-diagnostics ping > /dev/null 2>&1; do
    sleep 1
done
echo "  ✅ RabbitMQ ready"

# Wait for backend
echo "  ⏳ Waiting for Backend..."
sleep 5
until curl -sf http://localhost:3005/api/v1/health/ready/ > /dev/null 2>&1; do
    sleep 2
done
echo "  ✅ Backend ready"

echo ""
echo "🎉 All services are running!"
echo ""
echo "📋 Service URLs:"
echo "  - Backend API:       http://localhost:3005"
echo "  - API Docs:          http://localhost:3005/swagger/"
echo "  - RabbitMQ UI:       http://localhost:15673 (guest/guest)"
echo "  - PostgreSQL:        localhost:5433"
echo "  - Redis:             localhost:6380"
echo ""
echo "🧪 To test push notifications:"
echo "  docker compose exec backend python test_push_notification.py"
echo ""
echo "📊 View logs:"
echo "  docker compose logs -f backend"
echo "  docker compose logs -f celery-worker"
echo ""
echo "🛑 Stop services:"
echo "  docker compose down"
echo ""
echo "📚 Full documentation: PUSH_NOTIFICATION_TESTING_GUIDE.md"
echo ""
