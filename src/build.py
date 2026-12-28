"""
build.py -- harmonize four in-rolls local-election datasets into one
candidate-level frame for the excess-entry analyses.

Inputs and checksums are in data_sources.json.
"""

from __future__ import annotations

import argparse
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

from sources import source_path

WOMAN = re.compile(r"\(Woman\)|महिला|म्हिला|female|woman", re.I)
CASTE_MAP = {
    "अनारक्षित": "General",
    "general": "General",
    "unreserved": "General",
    "अनुसूचित जाति": "SC",
    "scheduled tribe": "ST",
    "scheduled caste": "SC",
    "अनु0जाति": "SC",
    "अनु0जा0": "SC",
    "अनु0जनजाति": "ST",
    "अनु0ज0जा0": "ST",
    "अनु0ज0जाति": "ST",
    "अ0पि0व0": "OBC",
    "अ0पि0वर्ग": "OBC",
    "sc": "SC",
    "अनुसूचित जनजाति": "ST",
    "st": "ST",
    "अन्य पिछड़ा वर्ग": "OBC",
    "अन्य पिछडा वर्ग": "OBC",
    "obc": "OBC",
    "अति पिछड़ा वर्ग": "OBC",
    "पिछड़ा वर्ग": "OBC",
}


def norm_name(s) -> str:
    if pd.isna(s):
        return ""
    s = str(s).replace("\u200d", "").replace("\u200c", "")
    s = unicodedata.normalize("NFC", s)
    return re.sub(r"\s+", " ", s).strip().upper()


def caste_of(res: str) -> str:
    if pd.isna(res):
        return "Unknown"
    r = WOMAN.sub("", norm_name(res)).lower().replace(" ", "").strip("()")
    return CASTE_LABELS.get(r, "General" if not r else "Other")


CASTE_LABELS = {norm_name(k).lower().replace(" ", ""): v for k, v in CASTE_MAP.items()}


def _frame(df, seat_keys, name, father, res, votes, state, year, post):
    out = pd.DataFrame()
    out["seat_id"] = df[seat_keys].astype(str).agg("|".join, axis=1)
    out["cand_name"] = df[name].map(norm_name)
    out["father_name"] = df[father].map(norm_name) if father else ""
    out["votes"] = pd.to_numeric(df[votes], errors="coerce") if votes else np.nan
    out["woman_seat"] = df[res].astype("string").str.contains(WOMAN).astype("Int64")
    out["caste"] = df[res].map(caste_of)
    out["state"] = state
    out["year"] = year
    out["post"] = post
    return out


def uttarakhand(raw):
    uk = raw.loc[raw["निर्वाचित पद"].str.strip() == "प्रधान (ग्राम पंचायत)"].copy()
    # Distinct results can share a place name. Keep prefixes and qualifiers.
    keys = [
        "Year",
        "जनपद",
        "विकास खण्‍ड",
        "ग्राम पंचायत",
        "विजयी प्रत्‍याशी का नाम",
        "प्रथम रनर अप प्रत्‍याशी का नाम",
    ]
    uk["contest"] = uk.groupby(keys, dropna=False).ngroup()
    group = uk.groupby("contest")
    if uk.duplicated(["contest", "क्रमांक"]).any():
        raise ValueError("Repeated Uttarakhand serial")
    votes = "प्राप्‍त मत.2"
    ranked = uk.sort_values(votes, ascending=False).groupby("contest").cumcount()
    bad = (
        uk[votes].isna()
        | ((ranked == 0) & uk[votes].ne(uk["प्राप्‍त मत"]))
        | ((ranked == 1) & uk[votes].ne(uk["प्राप्‍त मत.1"]))
        | group["क्रमांक"].transform("max").ne(group["क्रमांक"].transform("size"))
    )
    uk.loc[uk.contest.isin(uk.loc[bad, "contest"]), votes] = np.nan
    return _frame(
        uk,
        ["Year", "contest"],
        "अभ्‍यर्थी का नाम",
        "पिता/पति का नाम",
        "आरक्षण स्थिति",
        votes,
        "Uttarakhand",
        uk.Year,
        "pradhan",
    )


def bihar():
    keys = ["district_code", "block_code", "unit_code"]
    filters = [("office", "=", "mukhiya")]
    cand = pd.read_parquet(
        source_path("bihar"),
        filters=filters,
        columns=keys
        + ["candidate_name", "father_husband_name", "votes", "sr_no_repeated"],
    )
    seats = pd.read_parquet(
        source_path("bihar_seats"),
        filters=filters,
        columns=keys + ["code_repeated", "reserved_raw", "candidate_rows"],
    )
    # Two places share one code and the same returns. Do not duplicate them.
    unique = seats[~seats.code_repeated]
    d = cand.merge(unique, on=keys, validate="many_to_one")
    if len(d) != unique.candidate_rows.sum():
        raise ValueError("Unmatched Bihar rows")
    d = d[~d.groupby(keys).sr_no_repeated.transform("any")]
    return _frame(
        d,
        keys,
        "candidate_name",
        "father_husband_name",
        "reserved_raw",
        "votes",
        "Bihar",
        2016,
        "mukhiya",
    )


def complete_up_groups(u, keys):
    # vote_percentage stores counts. The next column holds percentages
    # rounded to two decimals, so each can be off by 0.005 points.
    places = [u[k] for k in keys]
    winners = u.result.eq("विजेता").groupby(places).transform("sum")
    pct = u["Unnamed: 15"].groupby(places)
    tolerance = 0.005 * pct.transform("size") + 1e-7
    complete = (pct.transform("sum") - 100).abs() <= tolerance
    return (winners == 1) & (complete | (pct.transform("count") == 0))


def build():
    frames = [bihar()]
    r = pd.read_csv(source_path("rajasthan"), low_memory=False)
    r = r[r.ElectionType == "General Election"]
    keys = ["District", "PanchayatSamiti", "NameOfGramPanchayat"]
    groups = r.groupby(keys)
    r = r[
        (groups.CategoryOfGramPanchayat.transform("nunique") == 1)
        & (
            groups.ContestingCandidateSerialNo.transform("nunique")
            == groups.ContestingCandidateSerialNo.transform("size")
        )
    ]
    frames.append(
        _frame(
            r,
            ["District", "PanchayatSamiti", "NameOfGramPanchayat"],
            "NameOfContestingCandidate",
            "FatherHusbandOfContestingCandidate",
            "CategoryOfGramPanchayat",
            None,
            "Rajasthan",
            2020,
            "sarpanch",
        )
    )

    u = pd.read_csv(source_path("up"), low_memory=False)
    keys = ["zila", "block", "gram_panchayat"]
    u = u[complete_up_groups(u, keys)]
    frames.append(
        _frame(
            u,
            ["zila", "block", "gram_panchayat"],
            "candidate_name_2021",
            "father_husband_name_2021",
            "reservation",
            "vote_percentage",
            "UP",
            2021,
            "pradhan",
        )
    )

    frames.append(
        uttarakhand(pd.read_csv(source_path("uttarakhand"), low_memory=False))
    )
    out = pd.concat(frames, ignore_index=True)
    out["seat_id"] = out.state + "::" + out.seat_id
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="tables/candidates.csv.gz")
    a = ap.parse_args()
    df = build()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out, index=False, compression="gzip")
    print(
        f"built {len(df):,} candidates across "
        f"{df.seat_id.nunique():,} GP-head seats, "
        f"{df.state.nunique()} states -> {a.out}"
    )
