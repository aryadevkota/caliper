"""Validated boundary types; the model supplies requests, never UI markup or settings."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, TypeAdapter, model_validator

class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid')

class DialProposal(Contract):
    tension: FiniteFloat = Field(ge=0, le=20)
    stitch_length: FiniteFloat = Field(ge=0, le=20)
    stitch_width: FiniteFloat = Field(ge=0, le=20)
    needle: str = Field(max_length=300)
    foot: str = Field(max_length=300)
    stitch_type: str = Field(max_length=300)

class Safety(Contract):
    severity: Literal['UNVERIFIED','WARNING','CRITICAL']
    message: str

class PatternArtifact(Contract):
    kind: Literal['pattern']
    name: str
    unit: Literal['cm']
    waist: FiniteFloat = Field(gt=0)
    length: FiniteFloat = Field(gt=0)
    ease: FiniteFloat = Field(ge=0)
    radius: FiniteFloat = Field(gt=0)
    outer_radius: FiniteFloat = Field(gt=0)
    cut_inner: FiniteFloat = Field(gt=0)
    cut_outer: FiniteFloat = Field(gt=0)
    seam_allowance: FiniteFloat = Field(ge=0)
    hem_allowance: FiniteFloat = Field(ge=0)
    panel_angle: FiniteFloat = Field(gt=0, le=3.141592653589793)
    panels: Literal[2]
    notes: str

    @model_validator(mode='after')
    def valid_geometry(self):
        import math
        if not (self.cut_inner > self.seam_allowance and self.outer_radius > self.radius and self.cut_outer >= self.outer_radius):
            raise ValueError('Invalid circle geometry')
        equal = lambda a,b: math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-7)
        if not all((equal(self.radius*2*self.panel_angle,self.waist+self.ease),equal(self.outer_radius-self.radius,self.length),equal(self.radius-self.cut_inner,self.seam_allowance),equal(self.cut_outer-self.outer_radius,self.hem_allowance))):
            raise ValueError('Inconsistent circle geometry')
        return self

class GarmentArtifact(Contract):
    kind: Literal['garment']
    name: str
    garment_id: str
    size_preset: str
    measurements_used_cm: dict[str, FiniteFloat]
    svg: str = Field(max_length=400000)
    cut_list: list[dict] = Field(max_length=16)
    notes: str

class FabricArtifact(Contract):
    kind: Literal['fabric']
    name: str
    weave: str | None = None
    needle_family: str | None = None
    notes: str
    caution: str | None = None
    id: str | None = None
    image_url: str | None = None
    image_source: str | None = None
    image_license: str | None = None
    image_license_url: str | None = None
    image_credit: str | None = None
    image_is_placeholder: bool | None = None
    sewing_tips: list[str] | None = None
    what_to_avoid: list[str] | None = None
    best_uses: list[str] | None = None
    source: Literal['local','web'] | None = None
    sources: list[dict[str,str]] | None = None

class YardageArtifact(Contract):
    kind: Literal['yardage']
    meters: FiniteFloat | None = Field(default=None, ge=0)
    yards: FiniteFloat | None = Field(default=None, ge=0)
    notes: str

Artifact = Annotated[PatternArtifact | GarmentArtifact | FabricArtifact | YardageArtifact, Field(discriminator='kind')]
artifact_adapter = TypeAdapter(Artifact)

class ToolText(str):
    """Backwards-compatible tool observation with trusted machine-readable metadata.

    Existing model adapters, CLI and evaluation tests still receive a string.
    Only local tool code can attach the typed payload; model prose cannot.
    """
    def __new__(cls, text: str, *, proposal: DialProposal | None = None,
                machine_id: str | None = None, safety: str | None = None):
        obj = super().__new__(cls, text)
        obj.proposal = proposal
        obj.machine_id = machine_id
        obj.safety = safety
        return obj
