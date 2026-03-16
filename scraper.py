
from fastapi import FastAPI
from pydantic import BaseModel
import pandas as pd
from scraper import scrape_channels
import time

app = FastAPI()

class RequestModel(BaseModel):
    keywords: list[str]
    target_channels: int = 100

@app.post("/scrape")
async def scrape(request: RequestModel):

    data = await scrape_channels(request.keywords, request.target_channels)

    df = pd.DataFrame(data)

    filename = f"channels_{int(time.time())}.xlsx"
    df.to_excel(filename, index=False)

    return {
        "status": "success",
        "rows": len(df),
        "file": filename
    }
