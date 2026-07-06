import praw
import logging
from datetime import datetime
from config import settings
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class RedditCollector(BaseCollector):
    def __init__(self):
        super().__init__()
        self.subreddits = [
            "Entrepreneur",
            "startups",
            "SaaS",
            "creators",
            "smallbusiness"
        ]
        
    def collect(self) -> list[RawItem]:
        if not settings.REDDIT_CLIENT_ID or not settings.REDDIT_CLIENT_SECRET:
            logger.warning("Reddit API credentials missing. Skipping Reddit.")
            return []

        reddit = praw.Reddit(
            client_id=settings.REDDIT_CLIENT_ID,
            client_secret=settings.REDDIT_CLIENT_SECRET,
            user_agent=settings.REDDIT_USER_AGENT
        )

        items = []
        for sub_name in self.subreddits:
            try:
                subreddit = reddit.subreddit(sub_name)
                # Fetch hot/top posts from today
                for submission in subreddit.top(time_filter="day", limit=15):
                    if submission.is_self: # Only text posts, not image/link spam
                        # Basic filtering: ignore very short posts (likely low signal)
                        if len(submission.selftext) < 200:
                            continue
                            
                        item = RawItem(
                            source="Reddit",
                            title=submission.title,
                            content=submission.selftext,
                            url=f"https://reddit.com{submission.permalink}",
                            published_at=datetime.utcfromtimestamp(submission.created_utc),
                            author=submission.author.name if submission.author else "deleted",
                            metadata={
                                "subreddit": sub_name,
                                "score": submission.score,
                                "num_comments": submission.num_comments
                            }
                        )
                        items.append(item)
            except Exception as e:
                logger.error(f"Failed fetching subreddit {sub_name}: {e}")
                
        return items

def collect() -> list[RawItem]:
    return RedditCollector().safe_collect()
