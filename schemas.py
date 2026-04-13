from pydantic import BaseModel, ConfigDict, Field

class PostBase(BaseModel):
    title:str = Field(min_length=1, max_length=100)
    content:str = Field(min_length=1)
    author:str = Field(min_length=1, max_length=50)

class PostCreate(PostBase):
    pass

class PostResponse(PostBase):
    #from_attributes=True allows a model to be initialized 
   # directly from an arbitrary Python object (like a database model) 
    #instead of just a dictionary
    model_config = ConfigDict(from_attributes=True)

    id: int
    date_posted: str