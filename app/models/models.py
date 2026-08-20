from pydantic import BaseModel
from typing import Union, Optional
from datetime import datetime


class UserClaims(BaseModel):
    sub: str
    permissions: list[str]


class Recurate(BaseModel):
    key: str
    updated: datetime
    public_records_modified: int
    curation_records_modified: int
    user: str
    message: Union[str, None]


class CeleryTask(BaseModel):
    id: str
    status: str
    result: Union[list[Recurate], None]


class QueryResult(BaseModel):
    result: list[
        dict[
            str,
            Union[
                str,
                int,
                float,
                datetime,
                dict[str, Union[str, list[float]]],
                list[Union[str, int, float, dict[str, Union[str, list[float]]]]],
                None,
            ],
        ]
    ]


class Result(BaseModel):
    id: str
    message: str


class ConditionalUpdateResult(BaseModel):
    message: Union[str, None]
    curation_records_modified: int
    public_records_modified: int


class UpdtResult(BaseModel):
    curation_submissions_modified: int
    curation_records_modified: int
    public_records_deleted: int
    public_records_modified: int


class ReplacementResult(BaseModel):
    num_records_modified: int
    records_modified: list


class ValidationResult(BaseModel):
    num_invalid: int
    invalid_ids: list[str]


class TaxonResult(BaseModel):
    records_updated: int
    matched: list[dict[str, Union[str, None]]]
    unmatched: list[dict[str, Union[str, None]]]


class PurgeResult(BaseModel):
    message: str
    records_deleted: int


class TaxonDelta(BaseModel):
    taxonomy_message: str
    records_mult_match_count: int
    records_update_count: int
    records_no_update_count: int
    records_no_match_count: int
    records: list[dict[str, Union[str, None]]]


class Comment(BaseModel):
    commenter: str
    message: str
    timestamp: datetime


class Submission(BaseModel):
    persistent_id: str
    status: str
    dataset: str
    submitter: str
    bundles: Optional[list[str]] = None
    assigned_to: Optional[str] = None
    comments: Optional[list[Comment]] = None
    record_count: Optional[int] = None


fields_lookup: dict[str, list[str]] = {
    "curation.records": [
        "dwc:decimalLatitude",
        "dwc:decimalLongitude",
        "dwc:eventDate",
        "dwc:scientificName",
        "dwc:establishmentMeans",
        "informalGroup",
        "dwc:vernacularName",
        "dwc:kingdom",
        "dwc:phylum",
        "dwc:class",
        "dwc:order",
        "dwc:family",
        "dwc:genus",
        "dwc:specificEpithet",
        "dwc:institutionCode",
        "dcterms:title",
        "dwc:acceptedNameUsage",
        "dwc:infraspecificEpithet",
        "dwc:individualCount",
        "dwc:rightsHolder",
        "dwc:samplingProtocol",
        "dwc:threatStatus",
        "dwc:basisOfRecord",
        "dwc:verbatimIdentification",
        "dwc:dateIdentified",
        "dwc:recordedBy",
        "dwc:identifiedBy",
        "dwc:identificationQualifier",
        "dwc:identificationRemarks",
        "dwc:scientificNameAuthorship",
        "dwc:taxonRank",
        "dwc:organismRemarks",
        "dwc:occurrenceStatus",
        "dwc:preparations",
        "dwc:associatedSequences",
        "dwc:lifeStage",
        "dwc:reproductiveCondition",
        "dwc:coordinateUncertaintyInMeters",
        "dwc:locality",
        "dwc:habitat",
        "dwc:occurrenceID",
        "dwc:materialSampleID",
        "dwc:datasetID",
    ],
    "public.records": [
        "persistent_id",
        "accepted_name_usage",
        "associated_sequences",
        "basis_of_record",
        "date_identified",
        "dcterms_title",
        "decimal_latitude",
        "decimal_longitude",
        "establishment_means",
        "event_date",
        "geographic_uncertainty",
        "habitat",
        "identification_qualifier",
        "identification_remarks",
        "identified_by",
        "individual_count",
        "infraspecific_epithet",
        "institution_code",
        "life_stage",
        "locality",
        "location",
        "material_sample_id",
        "occurrence_id",
        "occurrence_status",
        "organism_remarks",
        "preparations",
        "recorded_by",
        "reproductive_condition",
        "rights_holder",
        "sampling_protocol",
        "scientific_name",
        "scientific_name_authorship",
        "taxon_rank",
        "threat_status",
        "verbatim_identification",
        "last_updated",
        "submission_id",
        "version",
    ],
    "curation.taxonomy": [
        "scientific_name_id",
        "accepted_name_author",
        "accepted_name_created",
        "accepted_name_current",
        "accepted_name_updated",
        "accepted_name_usage",
        "accepted_name_usage_id",
        "accepted_name_validated",
        "canonical_name",
        "canonical_name_without_rank",
        "created",
        "cross_reference_active",
        "cross_reference_created",
        "cross_reference_id",
        "cross_reference_type",
        "cross_reference_updated",
        "is_current",
        "nomenclatural_code",
        "related_names_count",
        "scientific_name",
        "scientific_name_authorship",
        "taxon_rank",
        "updated",
        "validated",
        "conservation_code",
        "class_",
        "family",
        "informal_groups",
        "kingdom",
        "order",
        "phylum",
        "vernacular_names",
        "establishment_means",
    ],
}
