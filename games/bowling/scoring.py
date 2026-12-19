"""Ten-pin scoring from a flat list of rolls."""


def frames(rolls):
    """Returns 10 dicts: r (pins per roll), sym (symbols), score (frame score or None), cum (running total or None)."""
    out = []
    i = 0
    for f in range(10):
        fr = dict(r=[], sym=[], score=None, cum=None)
        out.append(fr)
        if i >= len(rolls):
            continue
        if f < 9:
            a = rolls[i]
            if a == 10:
                fr["r"] = [10]
                fr["sym"] = ["X"]
                if i + 2 < len(rolls):
                    fr["score"] = 10 + rolls[i + 1] + rolls[i + 2]
                i += 1
            else:
                fr["r"] = [a]
                fr["sym"] = ["-" if a == 0 else str(a)]
                if i + 1 < len(rolls):
                    b = rolls[i + 1]
                    fr["r"].append(b)
                    if a + b == 10:
                        fr["sym"].append("/")
                        if i + 2 < len(rolls):
                            fr["score"] = 10 + rolls[i + 2]
                    else:
                        fr["sym"].append("-" if b == 0 else str(b))
                        fr["score"] = a + b
                    i += 2
                else:
                    i += 1
        else:
            r = rolls[i:i + 3]
            fr["r"] = list(r)
            for k, v in enumerate(r):
                if v == 10:
                    s = "X"
                elif (k == 1 and r[0] < 10 and r[0] + v == 10) or (k == 2 and r[0] == 10 and r[1] < 10 and r[1] + v == 10):
                    s = "/"
                else:
                    s = "-" if v == 0 else str(v)
                fr["sym"].append(s)
            done = (len(r) == 3) or (len(r) == 2 and r[0] < 10 and r[0] + r[1] < 10)
            if done:
                fr["score"] = sum(r)
    total = 0
    for fr in out:
        if fr["score"] is None:
            break
        total += fr["score"]
        fr["cum"] = total
    return out


def total(rolls):
    t = 0
    for fr in frames(rolls):
        if fr["cum"] is not None:
            t = fr["cum"]
    return t


def game_over(rolls):
    return frames(rolls)[9]["score"] is not None


def next_roll_info(rolls):
    """(frame_index 0-9, roll_index_in_frame, fresh_rack_needed) for the next delivery, or None if finished."""
    i = 0
    for f in range(9):
        if i >= len(rolls):
            return f, 0, True
        if rolls[i] == 10:
            i += 1
        else:
            if i + 1 >= len(rolls):
                return f, 1, False
            i += 2
    r = rolls[i:]
    if len(r) == 0:
        return 9, 0, True
    if len(r) == 1:
        return 9, 1, r[0] == 10
    if len(r) == 2:
        if r[0] == 10:
            return 9, 2, r[1] == 10
        if r[0] + r[1] == 10:
            return 9, 2, True
    return None
