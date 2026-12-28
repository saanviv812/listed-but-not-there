"""Swap a suggested version that has no files for a version of the same name that has files."""


def live_version(rows, files):
    """For each dataset position, the position to show. files: dataset ID to file count, or None if not returned."""
    best = {}
    for i, d in enumerate(rows):
        n = files.get(d["cmrId"])
        if n and n > best.get(d["shortName"], (0, None))[0]:
            best[d["shortName"]] = (n, i)
    return [best[d["shortName"]][1] if files.get(d["cmrId"]) == 0 and d["shortName"] in best else i
            for i, d in enumerate(rows)]


def swap(ranked, show):
    """Keeps the order. If a swapped-in version is already in the list, it is shown once."""
    return [list(dict.fromkeys(show[i] for i in row)) for row in ranked]
