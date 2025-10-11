SOURDOUGH = [
    "A sourdough starter is a living culture of wild yeast and lactic acid bacteria kept in a jar of flour and water.",
    "Feed the starter every day with equal weights of flour and water, and keep it at room temperature so the yeast stays active.",
    "Bulk fermentation of the dough takes four to six hours, and stretch and fold sets every half hour build gluten strength without kneading.",
    "Bake the loaf in a preheated cast iron dutch oven with the lid on for twenty minutes so the steam gives the crust a good oven spring.",
]
POSTGRES = [
    "A B-tree index lets PostgreSQL find rows without scanning the whole table, which matters once a table grows past a few thousand rows.",
    "Run EXPLAIN ANALYZE to see whether the planner uses an index scan or falls back to a sequential scan for a slow query.",
    "Composite indexes follow the leftmost prefix rule, so the column order in the index must match how queries filter and sort.",
    "Partial indexes cover only the rows a query cares about, for example unprocessed jobs, and stay small and fast to update.",
]
RUNNING = [
    "Most of your weekly running mileage should be easy runs at a conversational pace, where you can still speak in full sentences.",
    "Increase weekly distance by about ten percent at most, and plan a lighter recovery week every month to avoid overuse injuries.",
    "Intervals and tempo runs improve speed, but one or two hard sessions a week is plenty for amateur runners training for a 10k.",
    "Sleep, hydration and good shoes matter as much as the training plan when you prepare for your first half marathon.",
]
DATABASE_TUNING = [
    "Database performance work starts with measuring: log slow queries and look at their query plans before changing anything.",
    "Adding the right index to PostgreSQL tables often turns a sequential scan into an index scan and cuts query time dramatically.",
    "Connection pooling with PgBouncer keeps the number of database connections low when many application workers talk to Postgres.",
    "Vacuum and analyze keep table statistics fresh so the query planner can choose good plans for joins and filters.",
]
