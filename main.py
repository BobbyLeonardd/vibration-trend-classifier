"""Classify an irregularly sampled vibration series and estimate when its baseline changed."""

import json
import math
import os


def _median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return 0.0
    m = n // 2
    return s[m] if n % 2 else 0.5 * (s[m - 1] + s[m])


def _quantile(xs, q):
    s = sorted(xs)
    if not s:
        return 0.0
    p = (len(s) - 1) * q
    lo = int(p)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (p - lo)


def _level(xs):
    """Local baseline: median of the readings that are not low (inactive) readings."""
    if not xs:
        return 0.0
    q75 = _quantile(xs, 0.75)
    core = [x for x in xs if x >= 0.5 * q75]
    if len(core) < 2:
        core = xs
    return _median(core)


def classify(times, values):
    n = len(values)
    if n < 15:
        return "insufficient_data", None
    span = times[-1] - times[0]
    if span < 14:
        return "insufficient_data", None

    half = min(6, max(2, n // 10))
    levels = []
    for i in range(n):
        levels.append(_level(values[max(0, i - half):i + half + 1]))

    rel = []
    for v, lv in zip(values, levels):
        if lv > 0:
            r = v / lv
            if 0.5 <= r <= 2.0:
                rel.append(abs(math.log(r)))
    sigma = min(1.4826 * _median(rel), 0.3) if rel else 0.0

    k0 = max(4, int(round(n * 0.2)))
    start_level = _level(values[:k0])
    if start_level <= 0:
        return "no_change", None
    tail_level = _level(values[-max(4, int(round(n * 0.25))):])
    p95 = _quantile(values, 0.95)
    threshold = max(start_level * math.exp(max(2.5 * sigma, 0.05)), 0.15 * p95)

    onset = -1
    for i in range(max(3, int(round(n * 0.08))), n):
        window = values[i:i + 5]
        if values[i] > threshold and _median(window) > threshold:
            onset = i
            break
    if onset < 0:
        # Rule C: a short elevated run only at the very end is not a confirmed change.
        end = n
        while end > 0 and values[end - 1] > threshold:
            end -= 1
        tail = n - end
        if 2 <= tail <= 5 and times[-1] - 0.5 * (times[end - 1] + times[end]) < 7:
            return "insufficient_data", None
        return "no_change", None

    peak = max(levels[onset:])
    peak_ratio = peak / start_level
    tail_ratio = tail_level / start_level
    spike = peak_ratio >= 1.5 and tail_level <= 0.78 * peak
    if not spike and tail_ratio < 1.15:
        return "no_change", None

    pre = times[:onset]
    post = times[onset:]
    if len(pre) < 6 or pre[-1] - pre[0] < 10 or len(post) < 7 or post[-1] - post[0] < 14:
        return "insufficient_data", None

    if spike:
        return "spike_recovery", times[onset]

    kk = max(4, int(round(n * 0.3)))
    xs = times[-kk:]
    ys = levels[-kk:]
    xm = sum(xs) / kk
    ym = sum(ys) / kk
    den = sum((x - xm) ** 2 for x in xs)
    slope = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / den if den else 0.0
    if slope * 14 / start_level > 0.05:
        return "sustained_rise", times[onset]
    return "step_stable", times[onset]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), encoding="utf-8") as fh:
            case = json.loads(fh.read())
        label, onset = classify(case["timestamps"], case["values"])
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"label": label, "onset_time": onset}) + "\n")


if __name__ == "__main__":
    main()