from fastapi import FastAPI
from typing import Optional
from pydantic import BaseModel
app = FastAPI()

@app.get('/')
def index():
    return "vanakkam da maple!"
@app.get('/home')
def home():
    return "home"
class bloG(BaseModel):
    title : str = "Leo"
    name : str = "Das"
    age : Optional[int] 
    Bcount : int = 23
@app.post('/home')
def home_create(b : bloG):
    return f"Naan dhaan da {b.title}. {b.title} {b.name}. My age is {b.age}."
@app.get('/home/folder')
def folder():
    return ['folder']
@app.get('/home/folder/{id}')
def asdf100(id: int):
    return ['folder',id]

