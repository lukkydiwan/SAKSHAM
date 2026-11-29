EDUCATION = {"10th": 0, "12th": 1, "diploma": 2, "bachelor": 3, "master": 4}


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Send a JSON profile object.")
    profile = {}
    for key in ("summary", "projects", "location", "mode", "education"):
        value = data.get(key, "")
        if not isinstance(value, str) or len(value) > 3000:
            raise ValueError(f"{key} must be text of at most 3000 characters.")
        profile[key] = value.strip()
    for key in ("skills", "roles"):
        values = data.get(key)
        if not isinstance(values, list) or not 1 <= len(values) <= 60 or any(
            not isinstance(v, str) or not v.strip() or len(v) > 120 for v in values
        ):
            raise ValueError(f"Enter 1 to 60 nonempty {key}, each up to 120 characters.")
        profile[key] = list(dict.fromkeys(v.strip().lower() for v in values))
    if profile["education"] not in EDUCATION or profile["mode"] not in ("", "on-site", "hybrid", "remote"):
        raise ValueError("Select a supported education level and work mode.")
    for key in ("location", "mode", "roles"):
        flag = data.get("require_" + key, False)
        if type(flag) is not bool or (flag and not profile[key]):
            raise ValueError(f"Select {key} before requiring it.")
        profile["require_" + key] = flag
    return profile


def preference_matches(p, row):
    return {
        "roles": bool(set(p["roles"]).intersection(row["roles"])),
        "location": bool(p["location"]) and p["location"].casefold() == row["location"].casefold(),
        "mode": bool(p["mode"]) and p["mode"] == row["mode"],
    }


def eligible(p, row):
    return EDUCATION[p["education"]] >= EDUCATION[row["min_education"]] and all(
        matches or not p["require_" + key] for key, matches in preference_matches(p, row).items()
    )
