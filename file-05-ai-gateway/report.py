"""Shows what each app used today."""
import sqlite3
from datetime import datetime, timezone

day = datetime.now(timezone.utc).date().isoformat()
rows = sqlite3.connect("usage.db").execute(
    "SELECT app, alias, model, COUNT(*), SUM(input), SUM(output), SUM(cost) FROM usage "
    "WHERE day = ? AND status = 'ok' GROUP BY app, alias, model ORDER BY SUM(cost) DESC", (day,)).fetchall()
print(f"{'App':<10}{'Name used':<11}{'Real model':<12}{'Requests':>8}{'Input':>9}{'Output':>9}{'Cost':>10}")
for app, alias, model, count, tokens_in, tokens_out, cost in rows:
    print(f"{app:<10}{alias:<11}{model:<12}{count:>8}{tokens_in:>9,}{tokens_out:>9,}{'$' + format(cost, '.4f'):>10}")
