"""Point-in-time aggregate using both effective and receipt cutoffs."""
import datetime as dt
from contract import STAMP

def cutoff(value):
    if not isinstance(value,str) or not STAMP.fullmatch(value):
        raise ValueError("UTC seconds required")
    dt.datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ")
    return value

def snapshot(conn,effective_through,known_through):
    a,b=map(cutoff,(effective_through,known_through))
    rows=conn.execute("""
    SELECT e.sku,SUM(e.delta) AS balance,COUNT(*) AS events
    FROM events e JOIN batches b USING(batch_id)
    WHERE e.effective_at<=? AND b.received_at<=?
    GROUP BY e.sku ORDER BY e.sku
    """,(a,b)).fetchall()
    return dict(effective_through=a,known_through=b,items=[dict(r) for r in rows])

def negative_intervals(conn,effective_through,known_through):
    """Group same-time adjustments before identifying negative balances."""
    a,b=map(cutoff,(effective_through,known_through))
    rows=conn.execute("""
    WITH ticks AS (
      SELECT e.sku,e.effective_at,SUM(e.delta) AS delta
      FROM events e JOIN batches b USING(batch_id)
      WHERE e.effective_at<=? AND b.received_at<=?
      GROUP BY e.sku,e.effective_at
    ), balances AS (
      SELECT sku,effective_at,SUM(delta) OVER(PARTITION BY sku ORDER BY effective_at) AS balance
      FROM ticks
    )
    SELECT sku,effective_at,balance FROM balances WHERE balance<0 ORDER BY sku,effective_at
    """,(a,b)).fetchall()
    return [dict(r) for r in rows]
