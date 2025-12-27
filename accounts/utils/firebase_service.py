import logging
from dataclasses import dataclass
from typing import List, Dict, Optional

from django.conf import settings
from firebase_admin import messaging, credentials, initialize_app

from accounts.models import FirebaseToken

logger = logging.getLogger(__name__)


@dataclass
class PushNotificationPayload:
    """Data class for push notification payload"""
    title: str
    body: str
    image: Optional[str] = None
    link: Optional[str] = None
    data: Optional[dict] = None


class FirebaseService:
    """
    Firebase Cloud Messaging service for sending push notifications.
    Handles initialization, sending to tokens/topics, and token management.
    """

    _app = None

    @classmethod
    def initialize(cls):
        """Initialize Firebase Admin SDK if not already initialized"""
        if cls._app is None:
            try:
                if not settings.FIREBASE_CREDENTIALS_PATH:
                    logger.warning("Firebase credentials not configured")
                    return

                cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
                cls._app = initialize_app(cred)
                logger.info("Firebase Admin SDK initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Firebase: {e}", exc_info=True)

    @classmethod
    def send_to_token(
        cls,
        token: str,
        payload: PushNotificationPayload,
        ttl: Optional[int] = None,
        collapse_key: Optional[str] = None
    ) -> Optional[str]:
        """
        Send notification to a single device token.

        Args:
            token: FCM device token
            payload: Notification payload
            ttl: Time to live in seconds
            collapse_key: Collapse key for message grouping

        Returns:
            Message ID if successful, None otherwise
        """
        cls.initialize()

        if not cls._app:
            return None

        try:
            # Build notification data
            data = payload.data or {}
            if payload.link:
                data['link'] = payload.link

            # Create message
            message = messaging.Message(
                notification=messaging.Notification(
                    title=payload.title,
                    body=payload.body,
                    image=payload.image
                ),
                data=data,
                token=token,
                android=messaging.AndroidConfig(
                    ttl=ttl,
                    collapse_key=collapse_key,
                    priority='high'
                ) if ttl or collapse_key else None
            )

            # Send message
            response = messaging.send(message)
            logger.info(f"Successfully sent message to token {token[:20]}...: {response}")
            return response

        except messaging.UnregisteredError:
            logger.warning(f"Token {token[:20]}... is unregistered")
            FirebaseToken.objects.filter(token=token).update(active=False, error='UNREGISTERED')
            return None
        except messaging.InvalidArgumentError as e:
            logger.warning(f"Invalid token {token[:20]}...: {e}")
            FirebaseToken.objects.filter(token=token).update(active=False, error='INVALID')
            return None
        except Exception as e:
            logger.error(f"Error sending to token {token[:20]}...: {e}", exc_info=True)
            return None

    @classmethod
    def send_multicast(
        cls,
        tokens: List[str],
        payload: PushNotificationPayload,
        ttl: Optional[int] = None,
        collapse_key: Optional[str] = None
    ) -> Dict:
        """
        Send notification to multiple device tokens (max 500).

        Args:
            tokens: List of FCM device tokens (max 500)
            payload: Notification payload
            ttl: Time to live in seconds
            collapse_key: Collapse key for message grouping

        Returns:
            Dictionary with success_count, failure_count, and responses
        """
        cls.initialize()

        if not cls._app or not tokens:
            return {'success_count': 0, 'failure_count': 0, 'responses': []}

        # Limit to 500 tokens per Firebase API limitation
        tokens = tokens[:500]

        try:
            # Build notification data
            data = payload.data or {}
            if payload.link:
                data['link'] = payload.link

            # Create multicast message
            message = messaging.MulticastMessage(
                notification=messaging.Notification(
                    title=payload.title,
                    body=payload.body,
                    image=payload.image
                ),
                data=data,
                tokens=tokens,
                android=messaging.AndroidConfig(
                    ttl=ttl,
                    collapse_key=collapse_key,
                    priority='high'
                ) if ttl or collapse_key else None
            )

            # Send multicast
            response = messaging.send_multicast(message)

            logger.info(
                f"Multicast sent: {response.success_count} success, "
                f"{response.failure_count} failed out of {len(tokens)}"
            )

            # Handle failed tokens
            if response.failure_count > 0:
                cls._handle_multicast_errors(tokens, response.responses)

            return {
                'success_count': response.success_count,
                'failure_count': response.failure_count,
                'responses': response.responses
            }

        except Exception as e:
            logger.error(f"Error sending multicast: {e}", exc_info=True)
            return {'success_count': 0, 'failure_count': len(tokens), 'responses': []}

    @classmethod
    def send_to_topic(
        cls,
        topic: str,
        payload: PushNotificationPayload,
        ttl: Optional[int] = None,
        collapse_key: Optional[str] = None
    ) -> Optional[str]:
        """
        Send notification to a topic.

        Args:
            topic: Topic name
            payload: Notification payload
            ttl: Time to live in seconds
            collapse_key: Collapse key for message grouping

        Returns:
            Message ID if successful, None otherwise
        """
        cls.initialize()

        if not cls._app:
            return None

        try:
            # Build notification data
            data = payload.data or {}
            if payload.link:
                data['link'] = payload.link

            # Create topic message
            message = messaging.Message(
                notification=messaging.Notification(
                    title=payload.title,
                    body=payload.body,
                    image=payload.image
                ),
                data=data,
                topic=topic,
                android=messaging.AndroidConfig(
                    ttl=ttl,
                    collapse_key=collapse_key,
                    priority='high'
                ) if ttl or collapse_key else None
            )

            # Send message
            response = messaging.send(message)
            logger.info(f"Successfully sent message to topic '{topic}': {response}")
            return response

        except Exception as e:
            logger.error(f"Error sending to topic '{topic}': {e}", exc_info=True)
            return None

    @classmethod
    def subscribe_to_topic(cls, tokens: List[str], topic: str) -> Dict:
        """
        Subscribe device tokens to a topic.

        Args:
            tokens: List of FCM device tokens (max 1000)
            topic: Topic name

        Returns:
            Dictionary with success_count, failure_count, and errors
        """
        cls.initialize()

        if not cls._app or not tokens:
            return {'success_count': 0, 'errors': []}

        tokens = tokens[:1000]

        try:
            response = messaging.subscribe_to_topic(tokens, topic)

            logger.info(
                f"Topic subscription result for '{topic}': "
                f"{response.success_count} success, {response.failure_count} failed"
            )

            if response.failure_count > 0:
                cls._handle_topic_errors(tokens, response.errors, 'subscribe', topic)

            return {
                'success_count': response.success_count,
                'failure_count': response.failure_count,
                'errors': response.errors
            }

        except Exception as e:
            logger.error(f"Error subscribing to topic {topic}: {e}", exc_info=True)
            return {'success_count': 0, 'failure_count': len(tokens), 'errors': [str(e)]}

    @classmethod
    def unsubscribe_from_topic(cls, tokens: List[str], topic: str) -> Dict:
        """
        Unsubscribe device tokens from a topic.

        Args:
            tokens: List of FCM device tokens (max 1000)
            topic: Topic name

        Returns:
            Dictionary with success_count, failure_count, and errors
        """
        cls.initialize()

        if not cls._app or not tokens:
            return {'success_count': 0, 'errors': []}

        tokens = tokens[:1000]

        try:
            response = messaging.unsubscribe_from_topic(tokens, topic)

            logger.info(
                f"Topic unsubscription result for '{topic}': "
                f"{response.success_count} success, {response.failure_count} failed"
            )

            if response.failure_count > 0:
                cls._handle_topic_errors(tokens, response.errors, 'unsubscribe', topic)

            return {
                'success_count': response.success_count,
                'failure_count': response.failure_count,
                'errors': response.errors
            }

        except Exception as e:
            logger.error(f"Error unsubscribing from topic {topic}: {e}", exc_info=True)
            return {'success_count': 0, 'failure_count': len(tokens), 'errors': [str(e)]}

    @classmethod
    def _handle_multicast_errors(cls, tokens: List[str], responses):
        """Handle errors from multicast sending"""
        invalid_tokens = []

        for idx, resp in enumerate(responses):
            if not resp.success:
                token = tokens[idx]
                exception = resp.exception

                if isinstance(exception, (messaging.UnregisteredError, messaging.InvalidArgumentError)):
                    logger.warning(f"Invalid/unregistered token {token[:20]}...: {exception}")
                    invalid_tokens.append(token)
                else:
                    logger.error(f"Error sending to token {token[:20]}...: {exception}")

        if invalid_tokens:
            FirebaseToken.objects.filter(token__in=invalid_tokens).update(
                active=False,
                error='MULTICAST_ERROR'
            )
            logger.info(f"Deactivated {len(invalid_tokens)} invalid tokens")

    @classmethod
    def _handle_topic_errors(cls, tokens: List[str], errors: List, action: str, topic: str):
        """Handle errors from topic subscription/unsubscription"""
        invalid_tokens = []

        for error in errors:
            idx = error.index
            token = tokens[idx]
            reason = error.reason

            logger.warning(
                f"Failed to {action} token {token[:20]}... to/from topic '{topic}': {reason}"
            )

            if reason in ['NOT_FOUND', 'INVALID_ARGUMENT', 'PERMISSION_DENIED']:
                invalid_tokens.append(token)

        if invalid_tokens:
            FirebaseToken.objects.filter(token__in=invalid_tokens).update(
                active=False,
                error=f'TOPIC_{action.upper()}_ERROR'
            )
            logger.info(f"Deactivated {len(invalid_tokens)} invalid tokens during topic {action}")


# Singleton instance
firebase_service = FirebaseService()
