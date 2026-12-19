"""Generate weekly exports from fault identities, independent of the app code."""

import json
import random
import sys
from pathlib import Path

# Each fault owns a persistent defect, with a release-dependent implementation.
# Distinct entries in the same module may share an exception and reporting site.
MODULES = {
    "Audio": ("Mixer", "Podcast", "Encoder", "Equalizer"),
    "Garden": ("Irrigation", "Weather", "Soil", "Valve"),
    "Museum": ("Gallery", "Tour", "Catalog", "Ticket"),
    "Transit": ("Fare", "Transfer", "Schedule", "Arrival"),
}


def generate(seed, directory):
    rng = random.Random(seed)
    weeks = [[], [], [], []]
    labels = {}
    for app, features in MODULES.items():
        for feature in features:
            for defect in ("stale-cache", "bad-unit", "expired-session"):
                identity = f"{app}/{feature}/{defect}"
                active = rng.sample(range(4), rng.randint(2, 4))
                for week in active:
                    for _ in range(rng.randint(1, 4)):
                        key = f"r_{rng.getrandbits(64):016x}"
                        labels[key] = identity
                        value = rng.randint(1, 99999)
                        owner = feature + ("Panel" if week < 2 else "Screen")
                        caller = f"{app}.{owner}.refresh"
                        if defect == "stale-cache":
                            error = f"CacheException: entry {value} no longer resident"
                            site = f"{app}.{feature}Cache." + ("get" if week < 2 else "read")
                        elif defect == "bad-unit":
                            error = f"IllegalArgumentException: invalid {feature} unit {value}"
                            site = f"{app}.Format.decode"
                        else:
                            error = f"SessionException: {feature} token expired"
                            site = f"{app}.Session.requireValid"
                        frames = [site, f"{app}.{feature}Model.sync", caller]
                        if rng.random() < 0.22:
                            frames.pop()
                        if rng.random() < 0.18:
                            frames.insert(1, f"{app}.Scheduler.run")
                        trace = [error]
                        for fn in frames:
                            trace.append(f"    at {fn}(Source.kt:{rng.randint(1, 500)})")
                        if rng.random() < 0.35:
                            trace[0] = (
                                "TaskException: worker stopped\n"
                                "    at java.util.Task.run(Task.java:7)\n"
                                "Caused by: " + error
                            )
                        day = week * 7 + rng.randint(1, 7)
                        lines = [
                            f"=== report {key} ===",
                            f"time: 2026-02-{day:02}T12:00:00Z",
                            f"release: 2.{week}",
                            f"device: Phone {rng.randint(1, 8)}",
                            "crashed: " + rng.choice(["yes", "no"]),
                        ]
                        if rng.random() < 0.8:
                            lines.append(f"user: u_{rng.randrange(60)}")
                        weeks[week].append("\n".join(lines + [""] + trace) + "\n")
    directory.mkdir(parents=True, exist_ok=False)
    for number, rows in enumerate(weeks, 1):
        rng.shuffle(rows)
        (directory / f"w{number}.txt").write_text("\n".join(rows))
    (directory / "labels.json").write_text(json.dumps(labels, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    generate(int(sys.argv[1]), Path(sys.argv[2]))
