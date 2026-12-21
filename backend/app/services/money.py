"""One way to print rupees everywhere: Indian grouping, ₹2,50,400 (never ₹250,400)."""


def inr(n: float) -> str:
    n = int(round(n))
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1])
        s = f"{head},{tail}"
    return f"{'-' if n < 0 else ''}₹{s}"
