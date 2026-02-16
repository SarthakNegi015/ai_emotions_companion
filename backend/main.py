from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from routes.chat import router as chat_router

app = FastAPI()

# CORS (already needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(chat_router)

# Serve frontend
app.mount(
    "/", 
    StaticFiles(directory="../frontend", html=True), 
    name="frontend"
)
