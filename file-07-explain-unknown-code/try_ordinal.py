import humanize

for n in (1, 2, 3, 21, -1, -2, -9, -21):
    print(f"ordinal({n:>3})  ->  {humanize.ordinal(n)}")
