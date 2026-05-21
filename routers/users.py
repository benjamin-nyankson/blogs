from fastapi import HTTPException, status, APIRouter, Depends
from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from sqlalchemy import select, func
import models
from schemas import PostResponse, UserCreate, UserResponse, UserUpdate, UserPrivate, Token
from sqlalchemy.orm import selectinload # for eager loading

from datetime import timedelta
from fastapi.security import OAuth2PasswordRequestForm

from auth import create_access_token, hash_password, oauth2_scheme, verify_access_token, verify_password

from config import settings


router = APIRouter()
user_not_found = "User not found"


@router.post("", response_model = UserPrivate, status_code=status.HTTP_201_CREATED)
async def create_user(user:UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(func.lower(models.User.username) == user.username.lower()))
    exist = result.scalars().first()

    if exist:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")
    
    result = await db.execute(select(models.User).where(func.lower(models.User.email) == user.email.lower()))
    exist = result.scalars().first()

    if exist:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists")
    
    new_user = models.User(
        username = user.username,
        email = user.email.lower(),
        password_hash = hash_password(user.password)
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

@router.post("/login", response_model=Token)
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    
    # look up user by email (case-insensitive)
    #NB: OAuth2PasswordRequestForm uses "username" field, but we treat it as email
    result = await db.execute(
        select(models.User).where(
            func.lower(models.User.email) == form_data.username.lower()
        )
    )

    user = result.scalars().first()

    #verify user exist and password is correc
    # dont reveal which one failed (for security practice)

    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code= status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password",
            headers={"WWW-Authenticate":"Bearer"}
        )
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data = {"sub":str(user.id)},
        expires_delta = access_token_expires
    )

    return Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=UserPrivate)
async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], 
    db:Annotated[AsyncSession, Depends(get_db)]
    ):
    """Get the currently authenticated user"""

    user_id = verify_access_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate":"Bearer"}
        )
    
    #valid user id
    try:
        user_id_int = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(
           status_code= status.HTTP_401_UNAUTHORIZED,
           detail= "",
            headers={"WWW-Authenticate":"Bearer"}
        )
    
    result = await db.execute(
        select(models.User)
        .where(models.User.id == user_id_int)
    )
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code= status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate":"Bearer"}
        )
    
    return user



@router.patch("/{user_id}", response_model=UserPrivate)
async def update_user(user_id:int, update_data:UserUpdate, db:Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where((models.User.id)==user_id))

    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=user_not_found)
    
    # check if username already exist

    if update_data.username is not None and update_data.username.lower() != user.username.lower():
        existing_user = (await db.execute(select(models.User).where(func.lower(models.User.username) == update_data.username.lower()))).scalars().first()
        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="username already exists")
        
    
    # check if email already exist

    if update_data.email is not None and update_data.email.lower() != user.email.lower():
        existing_user = (await db.execute(select(models.User).where(func.lower(models.User.email) == update_data.email.lower()))).scalars().first()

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