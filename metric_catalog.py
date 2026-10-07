"""What each regional metric actually measures, in plain words.

A number without its definition is close to useless: "obese 47%" means nothing
until you know it is a modelled age-standardised rate for adults, not a count
of people weighed. This catalogue carries, for every metric in the regional
layer, what it counts, why it matters, how it is measured, and the caveat a
reader needs before quoting it.

The text is written from each publisher's own definition of the series, not
invented. Where a metric cannot bear a comparison -- a volatile snapshot, a
count that reflects map coverage -- the caveat says so.
"""
from __future__ import annotations

# subtopic groups the cards into sections, the way a reader expects to browse
CATALOG = {
    # ── people ────────────────────────────────────────────────────────────
    "erp_population": {
        "subtopic": "Population",
        "counts": "Everyone usually resident in the council area at 30 June 2024.",
        "matters": "The denominator behind almost every other figure, and what "
                   "council services are sized against.",
        "measured": "ABS estimated resident population: the census count carried "
                    "forward with births, deaths and migration.",
        "caveat": None,
    },
    "population_change": {
        "subtopic": "Population",
        "counts": "How many more or fewer residents than a year earlier.",
        "matters": "Growth and decline shift demand for housing, services and "
                   "staff long before anyone notices locally.",
        "measured": "The difference between the 2023 and 2024 ABS estimates.",
        "caveat": None,
    },
    "population_change_pct": {
        "subtopic": "Population",
        "counts": "The same change expressed as a share of the population.",
        "matters": "Lets a small council's movement be read beside a large one.",
        "measured": "Annual change divided by the previous year's population.",
        "caveat": "Compare in percentage points, not percent of a percent.",
    },
    "population_density": {
        "subtopic": "Population",
        "counts": "Residents per square kilometre of the council area.",
        "matters": "Separates compact urban councils from large rural ones that "
                   "may have the same population spread over far more ground.",
        "measured": "Population divided by the council's land area.",
        "caveat": "A council-wide average: a mostly empty council with one town "
                  "reads as sparse even where people actually cluster.",
    },

    # ── economy ───────────────────────────────────────────────────────────
    "unemployment_rate": {
        "subtopic": "Labour market",
        "counts": "The share of the local labour force without work and looking "
                  "for it.",
        "matters": "The headline read on whether a local economy is absorbing "
                   "the people in it.",
        "measured": "DEWR Small Area Labour Markets, smoothed quarterly series. "
                    "Small-area estimates are volatile, so DEWR publishes and "
                    "recommends the smoothed version, which is what is shown.",
        "caveat": "Modelled for small areas rather than surveyed in them, so a "
                  "council figure and the state figure are not the same "
                  "measurement.",
    },

    # ── health ────────────────────────────────────────────────────────────
    "current_smoker": {
        "subtopic": "Risk factors",
        "counts": "Adults who smoke, as a share of adults.",
        "matters": "The single largest preventable cause of death in Australia.",
        "measured": "PHIDU modelled estimate, age-standardised per 100 adults.",
        "caveat": "A modelled small-area estimate, not a local survey count.",
    },
    "obese": {
        "subtopic": "Risk factors",
        "counts": "Adults in the obese BMI range, as a share of adults.",
        "matters": "Tracks with diabetes, heart disease and joint disease, and "
                   "with the services a council's residents will need.",
        "measured": "PHIDU modelled estimate, age-standardised per 100 adults.",
        "caveat": "Modelled from national survey patterns applied to local "
                  "demographics -- nobody in the council was weighed for this.",
    },
    "overweight": {
        "subtopic": "Risk factors",
        "counts": "Adults overweight but not obese, as a share of adults.",
        "matters": "Read beside the obese figure rather than on its own.",
        "measured": "PHIDU modelled estimate, age-standardised per 100 adults.",
        "caveat": "Overweight and obese are separate bands here; do not add "
                  "them without saying so.",
    },
    "psych_distress": {
        "subtopic": "Mental health",
        "counts": "Adults reporting high or very high psychological distress.",
        "matters": "A leading indicator for demand on mental health services.",
        "measured": "PHIDU modelled estimate, age-standardised per 100 adults.",
        "caveat": "Distress is not a diagnosis; it measures how people reported "
                  "feeling, modelled to the local area.",
    },
    "risky_alcohol": {
        "subtopic": "Risk factors",
        "counts": "Adults drinking at levels considered risky to health.",
        "matters": "Feeds injury, chronic disease and demand on emergency care.",
        "measured": "PHIDU modelled estimate, age-standardised per 100 adults.",
        "caveat": "Self-reported consumption is generally under-stated.",
    },
    "physically_inactive": {
        "subtopic": "Activity",
        "counts": "Adults not meeting the physical activity guidelines.",
        "matters": "The counterweight to the sport facilities a council has.",
        "measured": "PHIDU modelled estimate against the 2014 guidelines, "
                    "age-standardised per 100 adults.",
        "caveat": "Measured against the 2014 guidelines specifically.",
    },

    # ── environment ───────────────────────────────────────────────────────
    "pm25_indicative": {
        "subtopic": "Air quality",
        "counts": "Fine particles in the air at the council's monitoring "
                  "station, right now.",
        "matters": "Fine particles reach deep into the lungs; in Tasmania they "
                   "come mostly from wood smoke and bushfire.",
        "measured": "EPA Tasmania BLANkET network, indicative reading updated "
                    "roughly every ten minutes. Where a council has several "
                    "stations the readings are averaged.",
        "caveat": "A SNAPSHOT, not an annual average -- it can change within "
                  "the hour, so it should not be read as a lasting judgement "
                  "of a council's air. Seven councils have no station at all.",
    },

    # ── sport ─────────────────────────────────────────────────────────────
    "sport_rec_venues": {
        "subtopic": "Facilities",
        "counts": "Sport and recreation venues mapped in the council area -- "
                  "gyms, courses, pools, courts, clubs and studios.",
        "matters": "What is physically there for people to be active in.",
        "measured": "Counted from venues mapped in OpenStreetMap and Overture "
                    "and assigned to a council by coordinate.",
        "caveat": "This counts MAPPED venues, not an official registry. A "
                  "better-mapped council will look better supplied than one "
                  "that is simply less mapped.",
    },
}

# Topics in the order a reader should meet them.
TOPIC_ORDER = ("people", "economy", "health", "environment", "sport")
TOPIC_LABEL = {
    "people": "People", "economy": "Economy", "health": "Health",
    "environment": "Environment", "sport": "Sport",
}


def describe(metric: str) -> dict:
    """The catalogue entry for a metric, or an honest blank."""
    return CATALOG.get(metric, {
        "subtopic": "Other", "counts": None, "matters": None,
        "measured": None, "caveat": None,
    })
