"""Fill an empty library with a few articles without touching the network:
python -m app.demo"""
import math

from sqlalchemy import select

from .db import Base
from .models import READY, Article, Tag
from .services import get_services

DEMO = [
    ("https://example.com/demo/sourdough", "Sourdough for impatient people", ["food"], """
A sourdough starter is just flour, water and time. Wild yeast and lactic acid bacteria live in the mix and make bread rise without packaged yeast.
Feed the starter once a day with equal weights of flour and water. When it doubles within six hours of a feeding, it is ready to bake with.
The long part of the process is bulk fermentation. Four to six hours at room temperature, with a few sets of stretch and folds, build the gluten without any kneading.
Bake in a cast iron pot with the lid on for the first twenty minutes. The trapped steam keeps the crust soft long enough for the loaf to spring up, then the lid comes off for colour.
"""),
    ("https://example.com/demo/postgres-indexes", "Why your Postgres query is slow", ["dev", "databases"], """
Most slow queries are slow for one reason: the database reads far more rows than it returns. EXPLAIN ANALYZE shows whether PostgreSQL used an index or scanned the whole table.
A B-tree index on the filtered column usually fixes a sequential scan. For queries that filter on one column and sort by another, a composite index in the same order helps both steps.
Partial indexes cover only the rows a query cares about, such as unprocessed jobs. They stay small, fit in memory and are cheap to update.
Indexes are not free. Every insert and update has to maintain them, so drop the ones that pg_stat_user_indexes shows are never used.
"""),
    ("https://example.com/demo/caching", "A practical guide to caching with Redis", ["dev"], """
A cache trades freshness for speed. Before adding one, decide how stale the data is allowed to be, because that decides the expiry time.
The simplest pattern is cache-aside: read from Redis, on a miss read from the database and write the result back with a TTL.
Invalidate on write when users must see their own changes immediately. For everything else a short TTL is simpler and good enough.
Watch out for a thundering herd when a popular key expires. A lock or a slightly randomised TTL keeps hundreds of workers from rebuilding the same value at once.
"""),
    ("https://example.com/demo/half-marathon", "Training for a first half marathon", ["sport"], """
Most training should be easy running at a pace where you can still talk in full sentences. It builds the aerobic base that carries you through the race.
Increase weekly distance slowly, by about ten percent, and take a lighter week every month. Overuse injuries come from doing too much too soon, not from a lack of effort.
One interval session and one tempo run a week are enough to get faster. The long run on the weekend is the session that matters most.
In the last two weeks reduce the volume and keep a little intensity. Sleep and hydration do more for race day than any last-minute workout.
"""),
    ("https://example.com/demo/houseplants", "Keeping houseplants alive in winter", ["home"], """
Plants grow slowly in winter because there is less light, so they need much less water. Overwatering is the most common way to lose a houseplant in the cold months.
Check the soil with a finger before watering. If the top few centimetres are still moist, wait a few more days.
Move plants closer to the brightest window, but keep them away from cold glass and from radiators, which dry the air and the leaves.
Skip fertiliser until spring. A plant that is barely growing cannot use it, and the salts build up in the soil.
"""),
    ("https://example.com/demo/compound-interest", "Compound interest, explained without formulas", ["money"], """
Compound interest means you earn interest on the interest you already earned. Early on the effect is small, and after a couple of decades it does most of the work.
Time matters more than the amount. Someone who invests a small sum every month from their twenties often ends up with more than someone who starts with larger sums in their forties.
Fees compound too, in the other direction. A one percent yearly fee looks tiny but can take a large share of the final amount over thirty years.
The rule of 72 gives a quick estimate: divide 72 by the yearly return to get the number of years it takes for money to double.
"""),
]


def main() -> None:
    services = get_services()
    Base.metadata.create_all(services.session_factory.kw["bind"])
    added = 0
    with services.session_factory() as session:
        for url, title, tag_names, text in DEMO:
            if session.scalar(select(Article).where(Article.url == url)):
                continue
            text = text.strip()
            tags = []
            for name in tag_names:
                tag = session.scalar(select(Tag).where(Tag.name == name)) or Tag(name=name)
                tags.append(tag)
            words = len(text.split())
            article = Article(
                url=url, title=title, site="example.com", status=READY, content=text, word_count=words,
                reading_minutes=max(1, math.ceil(words / services.settings.words_per_minute)),
                summary=services.summarizer.summarize(title, text), created_at=services.clock(),
                fetched_at=services.clock(), tags=tags,
            )
            session.add(article)
            session.commit()
            services.index.index_article(article.id, title, text)
            added += 1
    print(f"Added {added} demo articles")


if __name__ == "__main__":
    main()
