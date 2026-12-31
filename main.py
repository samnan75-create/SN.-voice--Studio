from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, JSONResponse
import edge_tts
import imageio_ffmpeg
import asyncio

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

EFFECTS = {
    "normal": None,
    "mouse": "asetrate=36000,aresample=24000,atempo=0.6667",
    "chipmunk": "asetrate=43200,aresample=24000,atempo=0.6389",
    "robot": "tremolo=f=45:d=0.9",
    "monster": "asetrate=16800,aresample=24000,atempo=1.4286",
    "comedy": "asetrate=30000,aresample=24000,atempo=0.88"
}

@app.get("/")
async def home():
    return {"status": "SAMNAN AI Voice Studio Running"}

@app.post("/voice")
async def voice(
    text: str = Form(...),
    voice: str = Form("hi-IN-MadhurNeural"),
    pitch: str = Form("+0Hz"),
    cartoon: str = Form("normal")
):
    if cartoon not in EFFECTS:
        return JSONResponse(
            {"error": "Invalid voice effect"},
            status_code=400
        )

    try:
        communicate = edge_tts.Communicate(
            text, voice, pitch=pitch
        )

        audio = b""

        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio += chunk["data"]

        if cartoon == "normal":
            return Response(
                audio,
                media_type="audio/mpeg"
            )

        process = await asyncio.create_subprocess_exec(
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-loglevel", "error",
            "-i", "pipe:0",
            "-af", EFFECTS[cartoon],
            "-f", "mp3",
            "pipe:1",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        output, error = await process.communicate(audio)

        if process.returncode != 0:
            raise Exception(error.decode(errors="replace"))

        return Response(
            output,
            media_type="audio/mpeg"
        )

    except Exception as e:
        return JSONResponse(
            {"error": str(e)},
            status_code=500
        )
