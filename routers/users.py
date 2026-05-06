from fastapi import HTTPException, status, APIRouter, Request, Depends
from typing import Annotated
from sqlalchemy.orm import Session
from database import get_db
from sqlalchemy import select
import models
from schemas import PostResponse, UserCreate, UserResponse, UserUpdate

router = APIRouter()
user_not_found = "User not found"

@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user:UserCreate, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.User).where(models.User.username == user.username))
    exist = result.scalars().first()

    if exist:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")
    
    result = db.execute(select(models.User).where(models.User.email == user.email))
    exist = result.scalars().first()

    if exist:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists")
    
    new_user = models.User(
        username = user.username,
        email = user.email
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user

@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(user_id:int, update_data:UserUpdate, db:Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.User).where(models.User.id==user_id))

    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    # check if username already exist

    if update_data.username is not None and update_data.username != user.username:
        existing_user = db.execute(select(models.User).where(models.User.username == update_data.username)).scalars().first()

        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="username already exists")
        
    
    # check if email already exist

    if update_data.email is not None and update_data.email != user.email:
        existing_user = db.execute(select(models.User).where(models.User.email == update_data.email)).scalars().first()

        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="email already registered")
    
    user_data = update_data.model_dump(exclude_unset=True) #only update what the client sent 
    for field, value in user_data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


@router.delete("/users", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id:int, db:Annotated[Session, Depends(get_db)]):

    user = db.execute(select(models.User).where(models.User.id==user_id)).scalars().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    db.delete(user)
    db.commit()


@router.get("/users", response_model=list[UserResponse])
def get_users(db:Annotated[Session, Depends(get_db)]):
    res = db.execute(select(models.User))
    return res.scalars().all()


@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id:int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    return user

@router.get("/users/{user_id}/posts", response_model=list[PostResponse])
def get_user_posts(user_id:int, db:Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    result = db.execute(select(models.Post).where(models.Post.user_id==user_id))
    posts = result.scalars().all()
    return posts