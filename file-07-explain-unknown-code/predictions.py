import datetime as dt
import humanize as h
P=[("naturalsize(999_999)","1000.0 kB",lambda:h.naturalsize(999_999)),("naturalsize(1024)","1.0 kB",lambda:h.naturalsize(1024)),("intword(1_500)","1.5 thousand",lambda:h.intword(1500)),
("naturaldelta(45 days)","a month",lambda:h.naturaldelta(dt.timedelta(days=45))),("naturaldelta(90 minutes)","an hour",lambda:h.naturaldelta(dt.timedelta(minutes=90))),
("precisedelta(90_061 seconds)","1 day, 1 hour, 1 minute and 1 second",lambda:h.precisedelta(dt.timedelta(seconds=90061))),("fractional(0.333)","333/1000",lambda:h.fractional(.333)),
("apnumber(10)","10",lambda:h.apnumber(10)),("metric(1500, 'V')","1.50 kV",lambda:h.metric(1500,'V')),("intcomma('1234.5', 0)","1,235",lambda:h.intcomma('1234.5',0))]
R=[]
for n,p,f in P:
    try:a=str(f())
    except Exception as e:a=type(e).__name__
    R.append((n,p,a,p==a));print(R[-1])
