from fastapi import HTTPException, status, APIRouter, Depends
from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from sqlalchemy import select
import models
from schemas import PostResponse, UserCreate, UserResponse, UserUpdate
from sqlalchemy.orm import selectinload # for eager loading


router = APIRouter()
user_not_found = "User not found"

@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user:UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(models.User.username == user.username))
    exist = result.scalars().first()

    if exist:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")
    
    result = await db.execute(select(models.User).where(models.User.email == user.email))
    exist = result.scalars().first()

    if exist:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists")
    
    new_user = models.User(
        username = user.username,
        email = user.email
    )
    # db.add(new_user) is not awaited because it’s not an async operation.
    # What’s going on:
    # # add() simply registers the object with the SQLAlchemy session (puts it in the unit of work).
    # # It does not hit the database.
    # # So it runs synchronously in memory → no await needed.

    db.add(new_user) 
    await db.commit()
    await db.refresh(new_user)

    return new_user

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(user_id:int, update_data:UserUpdate, db:Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(models.User.id==user_id))

    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    # check if username already exist

    if update_data.username is not None and update_data.username != user.username:
        existing_user = (await db.execute(select(models.User).where(models.User.username == update_data.username))).scalars().first()
        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="username already exists")
        
    
    # check if email already exist

    if update_data.email is not None and update_data.email != user.email:
        existing_user = (await db.execute(select(models.User).where(models.User.email == update_data.email))).scalars().first()

        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="email already registered")
    
    user_data = update_data.model_dump(exclude_unset=True) #only update what the client sent 
    for field, value in user_data.items():
        setattr(user, field, value)

    await db.commit()
    await db.refresh(user)
    return user


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id:int, db:Annotated[AsyncSession, Depends(get_db)]):

    user = (await db.execute(select(models.User).where(models.User.id==user_id))).scalars().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    await db.delete(user)
    await db.commit()


@router.get("", response_model=list[UserResponse])
async def get_users(
    db:Annotated[AsyncSession, Depends(get_db)], 
    search:str="", 
    take:int=10, 
    skip:int=0
    ):
    query = (select(models.User))
    if search:
        query = query.where(models.User.username.contains(search))
    query = query.offset(skip).limit(take)
    res = await db.execute(query)
    return res.scalars().all()


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id:int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    return user

@router.get("/{user_id}/posts", response_model=list[PostResponse])
async def get_user_posts(user_id:int, db:Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    result = await db.execute(select(models.Post).options(selectinload(models.Post.author)).where(models.Post.user_id==user_id))
    posts = result.scalars().all()
    return posts