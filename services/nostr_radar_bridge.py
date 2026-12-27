"""
Nostr Radar Bridge — Free Bitcoin Intelligence
==============================================
Replaces X-based Comment Radar with Nostr OG signals.
"""
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    from services.nostr_signal_service import get_feed, get_og_roster, OG_ROSTER
    SIGNAL_SERVICE_AVAILABLE = True
except ImportError:
    SIGNAL_SERVICE_AVAILABLE = False
    logger.warning("nostr_signal_service not available")

TOP_OGS = {"saylor", "lyalden", "jeffbooth", "adam3us", "lopp", "gladstein",
           "parkerl", "odell", "gigi", "saifedean", "lawrencele", "snowden"}

def get_hot_nostr_signals(hours: int = 6, min_score: float = 50.0, limit: int = 10, classification: Optional[str] = None) -> List[Dict]:
    if not SIGNAL_SERVICE_AVAILABLE:
        logger.warning("[NOSTR] Signal service not available")
        return []
    try:
        feed = get_feed(limit=100, classification=classification)
        signals = feed.get("signals", [])
        logger.info(f"[NOSTR] get_hot_nostr_signals: {len(signals)} signals from feed, filtering hours={hours} min_score={min_score}")
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        results = []
        demo_skipped = 0
        for sig in signals:
            if sig.get("is_demo"):  # demo text is paired with real OG names: never use it as intelligence
                demo_skipped += 1
                continue
            ts_str = sig.get("created_at", "")
            try:
                ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00").replace("+00:00", ""))
            except:
                continue
            if ts < cutoff:
                continue
            score = sig.get("score") or sig.get("confidence_score") or 0
            if score is None or score < min_score:
                continue
            results.append({
                "id": sig.get("id"), "content": sig.get("content", ""),
                "author_id": sig.get("og_id", ""), "author_name": sig.get("og_name", ""),
                "author_tier": sig.get("og_tier", 3), "score": score,
                "classification": sig.get("classification", "NOISE"),
                "sentiment": sig.get("sentiment", 0), "category": sig.get("category", "general"),
                "created_at": ts_str, "is_top_og": sig.get("og_id", "") in TOP_OGS,
            })
        results.sort(key=lambda x: x["score"], reverse=True)
        logger.info(f"[NOSTR] get_hot_nostr_signals: {len(results)} passed filters ({demo_skipped} demo signals ignored)")
        return results[:limit]
    except Exception as e:
        logger.error(f"Error getting hot signals: {e}")
        return []

def get_article_priority_topic(min_score: float = 70.0, hours: int = 12) -> Optional[Dict]:
    signals = get_hot_nostr_signals(hours=hours, min_score=min_score, limit=20)
    if not signals:
        return None
    alphas = [s for s in signals if s["classification"] == "ALPHA"]
    if alphas:
        best = alphas[0]
        return {"topic": best["content"][:200], "source_signal": best,
                "reasoning": f"ALPHA signal from {best['author_name']} (score {best['score']:.0f})", "priority": "high"}
    top_og_signals = [s for s in signals if s["is_top_og"]]
    if top_og_signals:
        best = top_og_signals[0]
        return {"topic": best["content"][:200], "source_signal": best,
                "reasoning": f"Top OG signal from {best['author_name']} (score {best['score']:.0f})", "priority": "medium"}
    signal_class = [s for s in signals if s["classification"] == "SIGNAL"]
    if signal_class:
        best = signal_class[0]
        return {"topic": best["content"][:200], "source_signal": best,
                "reasoning": f"SIGNAL from {best['author_name']} (score {best['score']:.0f})", "priority": "normal"}
    return None



def _generate_tweet_with_llm(signal: dict) -> str:
    """
    Generate original tweet content from Nostr OG signal using xAI/Grok-3.
    Voice: proper capitalization, no hashtags, no em-dashes, no emoji clutter.
    """
    import os
    import json as _json
    import urllib.request
    import logging
    logger = logging.getLogger(__name__)

    try:
        xai_key = os.environ.get("XAI_API_KEY", "")
        if not xai_key:
            logger.warning("[NOSTR] XAI_API_KEY not set, cannot generate tweet")
            return None

        og_name = signal.get("author_name", "bitcoin og")
        content = signal.get("content", "")[:500]
        tier = signal.get("author_tier", 3)

        tier_context = {
            1: "legendary bitcoin figure",
            2: "respected bitcoin voice",
            3: "notable bitcoin commentator"
        }.get(tier, "bitcoin commentator")

        prompt = f"""Write a single tweet (under 280 chars) reacting to this signal from {og_name}, a {tier_context}.

Their take: {content}

Rules:
- proper capitalization (sentence case, capitalize proper nouns)
- no hashtags
- no em-dashes
- no emoji
- no "🧵" or thread markers
- no hedging ("I think", "maybe", "perhaps")
- sound like a cypherpunk, not a marketer
- add insight or amplify the point, don't just summarize

Just the tweet text, nothing else."""

        payload = _json.dumps({
            "model": "grok-3",
            "max_tokens": 300,
            "temperature": 0.8,
            "messages": [{"role": "user", "content": prompt}],
        }).encode()

        req = urllib.request.Request(
            "https://api.x.ai/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + xai_key},
        )
        resp = urllib.request.urlopen(req, timeout=30)
        data = _json.loads(resp.read())
        tweet = data["choices"][0]["message"]["content"].strip()

        # Clean any quotes the model might add
        tweet = tweet.strip('"').strip("'")

        logger.info(f"[NOSTR] Generated tweet from {og_name} signal: {tweet[:50]}...")
        return tweet

    except Exception as e:
        logger.error(f"[NOSTR] LLM tweet generation failed: {e}")
        return None


def generate_original_tweet_content() -> Optional[dict]:
    """
    Get a hot Nostr signal and generate original tweet content.
    Returns dict with signal info + generated tweet text.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        signals = get_hot_nostr_signals(min_score=60, hours=6)
        if not signals:
            logger.debug("[NOSTR] No hot signals for tweet generation")
            return None
        
        # Pick the hottest one
        top_signal = signals[0]
        
        # Generate tweet with LLM
        tweet_text = _generate_tweet_with_llm(top_signal)
        if not tweet_text:
            return None
        
        return {
            "tweet_text": tweet_text,
            "source_signal": top_signal,
            "og_name": top_signal.get("author_name", "unknown"),
            "score": top_signal.get("score", 0),
        }
        
    except Exception as e:
        logger.error(f"[NOSTR] generate_original_tweet_content failed: {e}")
        return None

def get_daily_spotlight(hours: int = 24, min_score: float = 55.0, limit: int = 5) -> List[Dict]:
    signals = get_hot_nostr_signals(hours=hours, min_score=min_score, limit=50)
    if not signals:
        return []
    by_category: Dict[str, Dict] = {}
    for sig in signals:
        cat = sig.get("category", "general")
        if cat not in by_category or sig["score"] > by_category[cat]["score"]:
            by_category[cat] = sig
    spotlight = sorted(by_category.values(), key=lambda x: x["score"], reverse=True)
    return [{"category": s["category"], "content": s["content"][:200], "author": s["author_name"],
             "score": s["score"], "classification": s["classification"]} for s in spotlight[:limit]]

def get_feed_status() -> Dict:
    try:
        from services.nostr_feed_worker import get_stats, get_relay_status
        stats = get_stats()
        relays = get_relay_status()
        return {"active": stats.get("worker_started", False), "events_cached": stats.get("events_cached", 0),
                "relays_connected": stats.get("relays_connected", 0), "relays_total": stats.get("relays_total", 0), "relays": relays}
    except Exception as e:
        return {"active": False, "error": str(e)}

if __name__ == "__main__":
    print("=== Nostr Radar Bridge Test ===")
    status = get_feed_status()
    print(f"Feed status: {status}")
    print("--- Hot Signals (last 24h, score >= 40) ---")
    signals = get_hot_nostr_signals(hours=24, min_score=40, limit=5)
    for s in signals:
        print(f"  [{s['score']:.0f}] {s['classification']} | {s['author_name']}: {s['content'][:80]}...")
    print("--- Article Priority Topic ---")
    topic = get_article_priority_topic()
    if topic:
        print(f"  {topic['reasoning']}")
    else:
        print("  No priority topic found")
