from fastapi import HTTPException, status, APIRouter, Request, Depends
from typing import Annotated
from database import get_db
from sqlalchemy import select
import models
from schemas import PostCreate, PostResponse, PostUpdate
from sqlalchemy.orm import selectinload # for eager loading
from sqlalchemy.ext.asyncio import AsyncSession


router = APIRouter()


# api routes

@router.get("/posts", response_model=list[PostResponse])
async def get_posts(db:Annotated[AsyncSession, Depends(get_db)]):
    res = await db.execute(select(models.Post).options(selectinload(models.Post.author)))
    return res.scalars().all()


@router.put("/posts/{post_id}", response_model=PostResponse)
async def update_post_full(post_id:int, post_data:PostCreate, db:Annotated[AsyncSession, Depends(get_db)]):

    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    if post_data.user_id != post.user_id:
        result = await db.execute(select(models.User).where(models.User.id == post_data.user_id))
        user = result.scalars().first()

        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    post.title = post_data.title
    post.content = post_data.content
    post.user_id = post_data.user_id

    await db.commit()
    await db.refresh(post, attribute_names=["author"]) # Ensures the author relationship is loaded and ready to use
    return post



@router.patch("/posts/{post_id}", response_model=PostResponse)
async def update_post_partial(post_id:int, post_data:PostUpdate, db:Annotated[AsyncSession, Depends(get_db)]):

    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    update_data = post_data.model_dump(exclude_unset=True) #only update what the client sent 
    for field, value in update_data.items():
        setattr(post, field, value)

    await db.commit()
    await db.refresh(post, attribute_names=["author"]) # Ensures the author relationship is loaded and ready to use
    return post

@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(post_id:int, db:Annotated[AsyncSession, Depends(get_db)]):

    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    await db.delete(post)
    await db.commit()


@router.get("/posts/{post_id}", response_model=PostResponse)
async def get_post_by_id(post_id:int, db:Annotated[AsyncSession, Depends(get_db)]):

    result = await db.execute(select(models.Post).options(selectinload(models.Post.author)).where(models.Post.id == post_id))
    post = result.scalars().first()
    if post:
        return post
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")



@router.post("/posts", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(post:PostCreate, db:Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(models.User.id == post.user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    new_post = models.Post(
        title = post.title,
        content = post.content,
        user_id = post.user_id
    )

    db.add(new_post)
    await db.commit()
    await db.refresh(new_post, attribute_names=["author"]) # Ensures the author relationship is loaded and ready to use
    return new_post
