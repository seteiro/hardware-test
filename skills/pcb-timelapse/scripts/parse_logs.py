"""Merge timestamped JSONL sessions and export relative events and safe tool excerpts."""
import argparse
import bisect
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path


# Scan decoded values, including JSON keys, so escaped text cannot hide a match.
# Do not copy input records, tool names, arguments, IDs or wall clocks to output.
PRIVATE = re.compile(
    r"[/\\](?:users?|home|root|applications|private|var|opt|volumes|tmp|etc|library|mnt|srv|data)[/\\]"
    r"|[a-z]:[/\\]|~[/\\]|\\\\[a-z0-9.-]+\\|(?:https?|ssh|file)://"
    r"|[\w.+-]+@[\w.-]+|(?<!\w)@[\w.-]+"
    r"|(?<!\d)(?:\+?\d[ .()-]*){10,15}(?!\d)"
    r"|(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)"
    r"|[\da-f]{1,4}::[\da-f:]*|::[\da-f]{1,4}\b|(?:[\da-f]{1,4}:){7}[\da-f]{1,4}"
    r"|[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}|[\da-f]{24,}"
    r"|(?:sk-|gh[op]_|github_pat_)[\w-]{4,}|(?:api[_ -]?key|passwd|password|secret|token|bearer)"
    r"|(?:session|dispatch|worker|task|ctx)[_-][\w-]+", re.I)


class Privacy:
    def __init__(self, config):
        rules = config.get("privacy", {})
        self.patterns = [PRIVATE] + [re.compile(p, re.I) for p in rules.get("extra_deny_patterns", [])]
        self.allowed = set(rules.get("allow_literals", []))

    def count(self, obj):
        if isinstance(obj, dict):
            return sum(self.count(k) + self.count(v) for k, v in obj.items())
        if isinstance(obj, (list, tuple, set)):
            return sum(self.count(v) for v in obj)
        if isinstance(obj, int) and obj >= 10**9:
            obj = str(obj)
        if isinstance(obj, str) and obj not in self.allowed:
            return sum(1 for p in self.patterns for _ in p.finditer(obj))
        return 0

    def check(self, obj):
        if self.count(obj):
            raise ValueError("Privacy scan failed. Review inputs locally.")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def arguments(doc):
    parser = argparse.ArgumentParser(description=doc)
    parser.add_argument("--config", type=Path, required=True, help="Project JSON configuration")
    parser.add_argument("--workdir", type=Path, required=True, help="Directory for events and previews")
    return parser


def config_at(path):
    """All paths inside the config are relative to the config directory."""
    cfg = read(path)
    base = path.resolve().parent
    video = cfg.setdefault("video", {})
    for flag, default in (("ffmpeg_bin", "ffmpeg"), ("ffprobe_bin", "ffprobe")):
        name = video.setdefault(flag, default)
        if "/" in name or "\\" in name:
            video[flag] = str(base / name)
    for key, val in dict(width=1920, height=1080, fps=30).items():
        if video.setdefault(key, val) != val:
            raise ValueError(f"{key} must be {val}")
    models = cfg["models"]
    if len(models) not in (1, 2, 3) or len({m["id"] for m in models}) != len(models):
        raise ValueError("Provide one, two or three models with distinct ids")
    if any(not isinstance(item.get("show_price", True), bool) for item in [cfg, *models]):
        raise ValueError("show_price must be a boolean")
    cfg.setdefault("logs", {}).setdefault("max_gap_seconds", 600)
    for model in models:
        for key in ("geometry_json", "hero_png"):
            model[key] = base / model[key]
        model["session_logs"] = [base / f for f in model["session_logs"]]
        if model.get("sparkline_metric", "violations") not in ("violations", "unconnected"):
            raise ValueError("Select violations or unconnected")
        costs = [model.get(key) for key in ("cost_usd", "cost_cny")]
        model["show_price"] = (cfg.get("show_price", True) and model.get("show_price", True)
                               and None not in costs)
        if model["show_price"]:
            if not all(math.isfinite(value) and value >= 0 for value in costs):
                raise ValueError("Costs must be finite and nonnegative")
        for key in ("accent_color", "dark_color"):
            model[key] = model[key].lstrip("#")
            if not re.fullmatch("[a-fA-F0-9]{6}", model[key]):
                raise ValueError("Expected six-digit RGB color")
    if cfg["logs"].get("usage_jsonl"):
        cfg["logs"]["usage_jsonl"] = base / cfg["logs"]["usage_jsonl"]
    return cfg


def rows(path):
    with path.open(encoding="utf-8-sig") as stream:
        for i, line in enumerate(stream, 1):
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    raise ValueError(f"Invalid JSONL at line {i}") from None


def timestamp(value):
    if isinstance(value, (int, float)) or re.fullmatch(r"\d+(\.\d+)?", str(value)):
        stamp = float(value)
        if not math.isfinite(stamp):
            raise ValueError("Invalid timestamp")
        return stamp / 1000 if stamp > 1e11 else stamp
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()


def code_values(value):
    """Inspect only code-bearing fields. Ignore filenames and command metadata."""
    if isinstance(value, str):
        if value.lstrip().startswith("{"):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                pass
        if isinstance(value, str):
            yield value
    if isinstance(value, list):
        for item in value:
            yield from code_values(item)
    if isinstance(value, dict):
        for key in ("function", "arguments", "input", "command", "cmd", "content", "code",
                    "edits", "newText", "new_string", "patch", "text"):
            if key in value:
                yield from code_values(value[key])


def output_values(value):
    """Keep CLI summaries intact, including stringified structured reports."""
    if isinstance(value, list):
        for item in value:
            yield from output_values(item)
    elif isinstance(value, dict):
        if "text" in value or "content" in value:
            yield from output_values(value.get("text", value.get("content")))
        else:
            yield json.dumps(value, ensure_ascii=False)
    elif isinstance(value, str):
        yield value


def normalize(row):
    """Yield a wall clock, the event's ending role, tool code and tool output."""
    msg = row.get("message") or row.get("payload") or row
    if not isinstance(msg, dict):
        return
    when = row.get("timestamp", msg.get("timestamp", row.get("ts", row.get("time", row.get("t")))))
    if when is None:
        return
    role = msg.get("role", msg.get("type", ""))
    body = msg.get("content", msg.get("output", ""))
    blocks = body if isinstance(body, list) else [body]
    outputs, calls = [], list(msg.get("tool_calls") or [])
    if msg.get("function_call"):
        calls.append(msg["function_call"])
    if role in ("function_call", "custom_tool_call", "tool_use", "toolCall", "tool_call"):
        role = "assistant"
        calls.append(msg)
    for item in blocks:
        if isinstance(item, dict):
            kind = item.get("type")
            if kind in ("tool_use", "toolCall", "function_call", "tool_call"):
                calls.append(item)
            if kind in ("tool_result", "toolResult", "function_call_output"):
                outputs.append(item.get("content", item.get("output")))
    if outputs or role in ("toolResult", "tool_result", "tool", "function", "function_call_output",
                            "custom_tool_call_output"):
        yield timestamp(when), "tool", "", "\n".join(output_values(outputs or body))
    elif role in ("assistant", "assistant_message", "model"):
        code = list(code_values(calls))
        # Generic transcripts occasionally embed submitted code in fenced blocks.
        for item in blocks:
            s = item.get("text", "") if isinstance(item, dict) else str(item)
            code.extend(re.findall(r"\x60{3}(?:python|py)?\s*\n(.*?)\x60{3}", s, re.S | re.I))
        yield timestamp(when), "model", "\n".join(code), ""
    elif role in ("user", "user_message"):
        yield timestamp(when), "idle", "", ""


def clean(text, privacy):
    """Drop suspicious lines entirely. Hide strings, comments and shell syntax."""
    kept = []
    for line in text.expandtabs(4).splitlines():
        if len(line) > 100 or privacy.count(line) or not line.isascii():
            continue
        line = line.split("#", 1)[0].rstrip()
        line = re.sub(r"""(['"])[^'"]*\1""", "...", line)
        if not re.fullmatch(r"[\w .,+*%:()=\[\]<>!-]{4,72}", line):
            continue
        if re.search(r"\b(?:os|sys|subprocess|open|print|env|exec|eval|path|importlib)\b"
                     r"|\w{28,}|\d{7,}|--", line, re.I):
            continue
        if not re.search(r"^\s*(?:from |import |def |for |class |if |return |[a-zA-Z_]\w*[.(\[]|"
                         r"[a-zA-Z_][\w, .]*\s*=)", line):
            continue
        if (not kept or line != kept[-1]) and not privacy.count(line):
            kept.append(line)
    return kept[:100]


# Accept both CLI/report summaries and compact V=... U=... progress lines.
METRIC = re.compile(
    r"(?<!\d)(?P<n>\d{1,8})\s*(?:条|个|项)?\s*(?P<post>(?:drc\s+)?violations?|unconnected(?:\s+items?)?|"
    r"违规(?:项)?|违反项|未连接|未连通)"
    r"|(?P<pre>\b(?:drc(?:\s+violations?)?|violations?|unconn\w*(?:\s+items?)?|opens?|[vu])\b|"
    r"""违规(?:项)?|未连接(?:项)?|未连通(?:项)?)['"\s:=：]*(?P<count>\d{1,8})(?!\d)""", re.I)


def readings(text):
    pair = [None, None]
    for match in METRIC.finditer(text):
        key = (match["post"] or match["pre"]).lower()
        index = int(key.startswith(("u", "open", "未")))
        if pair[index] is not None:
            yield pair
            pair = [None, None]
        pair[index] = int(match["n"] or match["count"])
    if any(x is not None for x in pair):
        yield pair


def build(model, settings, privacy, usage):
    records = []
    for file in model["session_logs"]:
        for row in rows(file):
            for stamp, role, code, output in normalize(row):
                records.append((stamp, role, clean(code, privacy), list(readings(output))))
    records.sort(key=lambda event: event[0])
    if not records:
        raise ValueError("No supported timestamped session messages")
    start = previous = records[0][0]
    gap = settings["max_gap_seconds"]
    if not math.isfinite(gap) or gap <= 0:
        raise ValueError("max_gap_seconds must be positive")
    activity, snippets, checks, wall, elapsed = [], [], [], [start], [0.0]
    removed = 0
    for stamp, role, lines, metrics in records:
        delta = stamp - previous
        at = elapsed[-1]
        if delta > gap:
            removed += delta
        elif delta > 0:
            if role != "idle":
                activity.append([at, at+delta, role])
            at += delta
        previous = stamp
        wall.append(stamp)
        elapsed.append(at)
        if lines and (not snippets or snippets[-1] != [at, lines]):
            snippets.append([at, lines])
        checks.extend([at, v, u] for v, u in metrics)
    seconds = elapsed[-1]
    if seconds <= 0:
        raise ValueError("No elapsed time remains. Check timestamps and max_gap_seconds.")

    milestones = sorted(model.get("milestones", []))
    if any(not 0 <= t <= seconds or not isinstance(label, str) for t, label in milestones):
        raise ValueError("Milestones use compressed seconds and public captions")
    event = dict(id=model["id"], seconds=seconds, removed_seconds=removed, activity=activity,
                 snippets=snippets, checks=checks, phases=milestones)
    if not model["show_price"]:
        return dict(event, charges=[], pricing="hidden", prices=[])

    def relative(t):
        i = bisect.bisect_right(wall, t)
        if i == 0 or i == len(wall):
            return 0 if i == 0 else seconds
        return min(elapsed[i], elapsed[i-1] + t - wall[i-1])

    # Receipts are increments. With no receipts, assign weight by active duration.
    charges = []
    for receipt in usage:
        if receipt["model_id"] != model["id"]:
            continue
        t = timestamp(receipt["timestamp"])
        amount = float(receipt["cost_usd"])
        if not math.isfinite(amount) or amount < 0:
            raise ValueError("Invalid usage amount")
        if start <= t <= previous and amount:
            charges.append((relative(t), amount))
    source = "usage" if charges else "activity"
    if charges:
        weights = [(t, t, weight) for t, weight in sorted(charges)]
    else:
        weights = [(a, b, b-a) for a, b, mode in activity if mode == "model"]
        weights = weights or [(a, b, b-a) for a, b, _ in activity] or [(0, seconds, seconds)]
    return dict(event, charges=weights, pricing=source, prices=[model["cost_usd"], model["cost_cny"]])


def main():
    args = arguments(__doc__).parse_args()
    cfg = config_at(args.config)
    privacy = Privacy(cfg)
    usage = cfg["logs"].get("usage_jsonl")
    receipts = list(rows(usage)) if usage and any(m["show_price"] for m in cfg["models"]) else []
    events = [build(model, cfg["logs"], privacy, receipts) for model in cfg["models"]]
    privacy.check(events)
    save(args.workdir / "events.json", events)
    for event in events:
        print(event["id"], round(event["seconds"], 2), "seconds,", len(event["snippets"]),
              "excerpts,", len(event["checks"]), "checks,", event["pricing"])


if __name__ == "__main__":
    main()
