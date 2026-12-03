"""Real Web Push notification delivery via the Push API + pywebpush.

Browser subscribes through the standard Push API and posts the subscription to
the backend (same-origin Flask proxy, no CORS changes needed). The backend
stores it in push_subscriptions and alert tasks deliver via pywebpush using
VAPID keys.
"""
import logging
import os
from typing import Any, Dict, List, Optional

from pywebpush import webpush, WebPushException
from sqlalchemy.orm import Session

from app.models.push_subscription import PushSubscription

logger = logging.getLogger(__name__)

VAPID_CLAIMS = {
    "sub": os.getenv("VAPID_SUBJECT", "mailto:alerts@analizator-deszczowki.local"),
}

_VAPID_PUBLIC: Optional[str] = None
_VAPID_PRIVATE: Optional[str] = None


def vapid_public_key() -> str:
    _ensure_vapid_keys()
    return _VAPID_PUBLIC


def vapid_private_key() -> str:
    _ensure_vapid_keys()
    return _VAPID_PRIVATE


def _ensure_vapid_keys() -> None:
    global _VAPID_PUBLIC, _VAPID_PRIVATE
    if _VAPID_PUBLIC is not None and _VAPID_PRIVATE is not None:
        return
    public = os.getenv("VAPID_PUBLIC_KEY")
    private = os.getenv("VAPID_PRIVATE_KEY")
    if public and private:
        _VAPID_PUBLIC, _VAPID_PRIVATE = public, private
    else:
        raise ValueError("Configure both VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY with the same stable key pair")


def save_subscription(
    db: Session,
    user_id: int,
    endpoint: str,
    p256dh_key: str,
    auth_key: str,
) -> PushSubscription:
                                                
    sub = (
        db.query(PushSubscription)
        .filter(PushSubscription.user_id == user_id, PushSubscription.endpoint == endpoint)
        .first()
    )
    if sub:
        sub.p256dh_key = p256dh_key
        sub.auth_key = auth_key
    else:
        sub = PushSubscription(
            user_id=user_id,
            endpoint=endpoint,
            p256dh_key=p256dh_key,
            auth_key=auth_key,
        )
        db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


def remove_subscription(db: Session, user_id: int, endpoint: str) -> bool:
                                                
    sub = (
        db.query(PushSubscription)
        .filter(PushSubscription.user_id == user_id, PushSubscription.endpoint == endpoint)
        .first()
    )
    if not sub:
        return False
    db.delete(sub)
    db.commit()
    return True


def get_subscriptions_for_user(db: Session, user_id: int) -> List[PushSubscription]:
                                                          
    return db.query(PushSubscription).filter(PushSubscription.user_id == user_id).all()


def _subscription_info(sub: PushSubscription) -> Dict[str, Any]:
    return {
        "endpoint": sub.endpoint,
        "keys": {"p256dh": sub.p256dh_key, "auth": sub.auth_key},
    }


def _delivery_result(subscription_info: Dict[str, Any], payload: str) -> tuple[bool, bool]:
\
\
\
\
       
    try:
        webpush(
            subscription_info=subscription_info,
            data=payload,
            vapid_private_key=vapid_private_key(),
            vapid_claims=VAPID_CLAIMS,
            ttl=86400,
        )
        return True, False
    except WebPushException as exc:
        if exc.response is not None and exc.response.status_code in (404, 410):
            logger.warning("Push subscription expired (%s), dropping", exc.response.status_code)
            return False, True
        logger.error("Push delivery failed: %s", exc)
        return False, False


def send_push(subscription_info: Dict[str, Any], payload: str) -> bool:
                                                                  
    ok, _dead = _delivery_result(subscription_info, payload)
    return ok


def send_to_user(
    db: Session,
    user_id: int,
    payload: str,
) -> Dict[str, int]:
\
\
\
       
    subs = get_subscriptions_for_user(db, user_id)
    sent = failed = dropped = 0
    for sub in subs:
        ok, dead = _delivery_result(_subscription_info(sub), payload)
        if ok:
            sent += 1
        elif dead:
            db.delete(sub)
            dropped += 1
        else:
            failed += 1
    db.commit()
    return {"sent": sent, "failed": failed, "dropped": dropped}
