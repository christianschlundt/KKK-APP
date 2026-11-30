from pydantic import BaseModel,Field,model_validator,ConfigDict
from typing import Annotated, Literal
from datetime import date
class Strict(BaseModel): model_config=ConfigDict(extra='forbid')
DimensionCm = Annotated[float, Field(gt=0, le=300, allow_inf_nan=False, strict=True)]
PackDimensions = tuple[DimensionCm, DimensionCm, DimensionCm]

class Item(Strict):
    dimensions_cm: PackDimensions | None = None
    name:str=Field(min_length=1,max_length=100); category:Literal['top','bottom','shoes','dress','outer','other']; grams:int=Field(gt=0,le=50000); source:Literal['measured','product','estimate']; formal:bool=False
    color:str=Field(default='',max_length=40); pattern:Literal['plain','stripe','check','print','unknown']='unknown'; style:Literal['casual','business','sport','beach','any']='any'; min_temp:float=Field(default=-30,ge=-60,le=60); max_temp:float=Field(default=50,ge=-60,le=70); rainproof:bool=False; wears:int=Field(default=30,ge=1,le=100); preference:int=Field(default=0,ge=-5,le=5); volume_ml:int|None=Field(default=None,gt=0,le=1000000); wearable:bool=True
    @model_validator(mode='after')
    def temperatures(self):
        if self.min_temp>self.max_temp: raise ValueError('Temperaturbereich ungültig')
        return self
class Occasion(Strict):
    name:str=Field(min_length=1,max_length=100); dress:Literal['casual','formal']='casual'; day:int=Field(default=0,ge=0,le=365); temperature:float|None=Field(default=None,ge=-60,le=70); rain:bool=False; style:Literal['casual','business','sport','beach','any']='any'
class Bag(Strict):
    dimensions_cm: PackDimensions | None = None
    id:str=Field(min_length=1,max_length=40); kind:Literal['hand','checked','personal']; limit:int=Field(gt=0,le=50000); tare:int=Field(ge=0,le=50000); volume_ml:int|None=Field(default=None,gt=0,le=1000000); return_limit:int|None=Field(default=None,gt=0,le=50000)
    @model_validator(mode='after')
    def valid(self):
        if self.tare>self.limit or (self.return_limit is not None and self.tare>self.return_limit): raise ValueError('Leergewicht über Limit')
        return self
class Station(Strict):
    name:str=Field(min_length=1,max_length=120); first_day:int=Field(ge=0,le=365); last_day:int=Field(ge=0,le=365)
    @model_validator(mode="after")
    def valid(self):
        if self.first_day>self.last_day:raise ValueError("Stationszeitraum ungültig")
        return self
class Trip(Strict):
    destination:str=Field(min_length=1,max_length=120); start:date; end:date; occasions:list[Occasion]=Field(min_length=1,max_length=60); bags:list[Bag]=Field(min_length=1,max_length=8); required:list[str]=Field(default_factory=list,max_length=100); worn:list[str]=Field(default_factory=list,max_length=12); laundry_days:list[int]=Field(default_factory=list,max_length=30); stations:list[Station]=Field(default_factory=list,max_length=20)
    @model_validator(mode='after')
    def valid(self):
        if self.end<self.start or (self.end-self.start).days>365: raise ValueError('Reisezeitraum ungültig')
        if any(o.day>(self.end-self.start).days for o in self.occasions) or any(d<0 or d>(self.end-self.start).days for d in self.laundry_days): raise ValueError('Tag außerhalb der Reise')
        if any(s.last_day>(self.end-self.start).days for s in self.stations):raise ValueError('Station außerhalb der Reise')
        if len({b.id for b in self.bags})!=len(self.bags): raise ValueError('Taschen-IDs nicht eindeutig')
        return self
class TripDraft(Strict):
    destination:str|None=None; start:date|None=None; end:date|None=None; occasions:list[Occasion]=Field(default_factory=list,max_length=60); missing:list[str]=Field(default_factory=list,max_length=20)
class TextRequest(Strict):
    quote_token: str | None = Field(default=None, pattern=r'^[0-9]{1,12}\.[a-f0-9]{16}\.[a-f0-9]{64}$')
    text:str=Field(min_length=1,max_length=2500); confirmed:bool=False; model:str|None=Field(default=None,max_length=200); units:int|None=Field(default=None,gt=0,le=1_000_000_000)
class IDs(Strict): ids:list[str]=Field(default_factory=list,max_length=200)
class PackCheck(Strict):
    checked: bool
    plan_revision: str = Field(pattern=r'^[a-f0-9]{64}$')

class ActualBagMove(Strict):
    plan_revision: str = Field(pattern=r'^[a-f0-9]{64}$')
    from_bag: str = Field(min_length=1, max_length=40)
    to_bag: str = Field(min_length=1, max_length=40)

class Simulation(Strict):
    luggage_source: Literal['planned', 'actual'] = 'planned'
    mode:Literal['omit','odyssey','rescue','souvenir']; item:str|None=None; bag:str|None=None; extra:int=Field(default=0,ge=0,le=50000); from_day:int=Field(default=0,ge=0,le=365); duration:Literal['48h','all']='all'; available_day:int|None=Field(default=None,ge=0,le=365)
class WeatherQuery(Strict):
    latitude:float=Field(ge=-90,le=90); longitude:float=Field(ge=-180,le=180); start:date; end:date; confirmed:bool=False
class Feedback(Strict): preference:int=Field(ge=-5,le=5)
class MediaRequest(Strict):
    task:Literal['vision','transcribe','avatar','gallery']; reference_ids:list[str]=Field(default_factory=list,max_length=12); confirmed:bool=False; consent:bool=False; count:int=Field(default=1,ge=1,le=20)

class Limits(Strict):
    month:int=Field(ge=0,le=1000000000); day:int=Field(ge=0,le=1000000000)
