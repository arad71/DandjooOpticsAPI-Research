import pandas as pd

from app import functions


class DummyMongoClient:
    def __init__(self, *args, **kwargs):
        pass

    def __getitem__(self, name):
        return self


def settings():
    return {
        "public": {"uri": "mongodb://public", "db": "public", "records": "records"},
        "curation": {"uri": "mongodb://curation"},
        "taxonomy": {"db": "curation", "records": "taxonomy"},
    }


def taxonomy_updates():
    return pd.DataFrame(
        [
            {
                "I.NomosID": 1001.0,
                "I.scientific_name": "Old canonical name",
                "I.canonical_name": "Old canonical name",
                "I.canonical_name_without_rank": "Old canonical name",
                "accepted_name_usage": "Current canonical name",
                "non_current_names": 1,
                "current_names": 1,
                "accepted_name_usage_error": float("nan"),
                "U.NomosID": 2002.0,
                "U.canonical_name": "Current canonical name",
                "U.canonical_name_without_rank": "Current canonical name",
                "U.scientific_name": "Current canonical name",
                "U.scientific_name_authorship": "Author",
                "U.taxon_rank": "species",
                "U.conservation_code": "P1",
                "U.class_": "Magnoliopsida",
                "U.family": "Testaceae",
                "U.informal_groups": ["test group"],
                "U.kingdom": "Plantae",
                "U.order": "Testales",
                "U.phylum": "Tracheophyta",
                "U.vernacular_names": ["test name"],
                "U.current": True,
            }
        ]
    )


def complete_public_record(**overrides):
    record = {
        "nomos_id": None,
        "scientific_name": "Old canonical name",
        "scientific_name_authorship": None,
        "taxon_rank": None,
        "accepted_name_usage": "Old canonical name",
        "threat_status": None,
        "kingdom": None,
        "phylum": None,
        "class_": None,
        "order": None,
        "family": None,
        "vernacular_names": None,
        "informal_groups": None,
    }
    record.update(overrides)
    return record


def patch_public_taxa_inputs(monkeypatch, public_records):
    monkeypatch.setattr(functions, "MongoClient", DummyMongoClient)
    monkeypatch.setattr(functions, "find_taxonomy", lambda taxonomy: taxonomy_updates())
    monkeypatch.setattr(
        functions,
        "get_distinct",
        lambda query, fields, collection, result_limit: public_records,
    )


def test_public_taxa_prefers_nomos_id_over_name(monkeypatch):
    patch_public_taxa_inputs(
        monkeypatch,
        [
            complete_public_record(
                nomos_id=1001,
                scientific_name="Name no longer present in taxonomy",
            )
        ],
    )

    message, report = functions.public_taxa(settings())

    assert message is None
    assert len(report) == 1
    row = report.iloc[0]
    assert row["matched_on"] == "NomosID"
    assert row["matching_error"] is None
    assert row["P.NomosID"] == 1001
    assert row["I.NomosID"] == 1001.0
    assert row["U.NomosID"] == 2002.0
    assert bool(row["update_required"]) is True


def test_public_taxa_falls_back_to_name_when_nomos_id_missing(monkeypatch):
    patch_public_taxa_inputs(monkeypatch, [complete_public_record()])

    message, report = functions.public_taxa(settings())

    assert message is None
    assert len(report) == 1
    row = report.iloc[0]
    assert row["matched_on"] == "canonical name"
    assert row["matching_error"] is None
    assert pd.isna(row["P.NomosID"])
    assert row["I.NomosID"] == 1001.0
    assert row["U.NomosID"] == 2002.0
    assert bool(row["update_required"]) is True
