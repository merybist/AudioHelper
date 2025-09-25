import re
import asyncio
import os
from pytubefix import YouTube
from moviepy.editor import VideoFileClip


import ssl
import certifi
import urllib.request

ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=certifi.where())


DOWNLOADS = "downloads"
os.makedirs(DOWNLOADS, exist_ok=True)

from moviepy.editor import VideoFileClip
import os

def convert_audio(video_path: str, audio_path: str, fmt: str = "mp3"):
    os.makedirs(os.path.dirname(audio_path), exist_ok=True)
    video_path = os.path.abspath(video_path)
    audio_path = os.path.abspath(audio_path)
    clip = VideoFileClip(video_path)

    if fmt.lower() not in ("mp3", "m4a"):
        fmt = "mp3"

    clip.audio.write_audiofile(audio_path, codec="mp3" if fmt == "mp3" else "aac")
    clip.close()


def parse_timecode(time_str: str) -> int | None:
    try:
        parts = list(map(int, time_str.split(":")))
        if len(parts) == 1:
            return parts[0]
        elif len(parts) == 2:
            m, s = parts
            return m * 60 + s
        elif len(parts) == 3:
            h, m, s = parts
            return h * 3600 + m * 60 + s
    except ValueError:
        return None

from pytubefix import YouTube
import os

DOWNLOADS = "downloads"
os.makedirs(DOWNLOADS, exist_ok=True)

async def download_youtube(url: str, filename: str = None) -> str:
    """
    Завантажує відео з YouTube у mp4.
    :param url: посилання на відео
    :param filename: ім'я для збереження (з .mp4)
    :return: шлях до файлу
    """
    yt = YouTube(url)
    stream = yt.streams.filter(progressive=True, file_extension="mp4").first()

    if not filename:
        filename = f"{yt.title}.mp4"

    filepath = os.path.join(DOWNLOADS, filename)
    stream.download(output_path=DOWNLOADS, filename=filename)
    return filepath


def cut_video(input_path: str, start: float, end: float, output_path: str):
    """
    Обрізає відео між start і end секунд за допомогою moviepy.

    :param input_path: шлях до вхідного відео
    :param start: час початку в секундах
    :param end: час кінця в секундах
    :param output_path: шлях до вихідного файлу
    """
    with VideoFileClip(input_path) as clip:
        clipped = clip.subclip(start, end)
        clipped.write_videofile(output_path, codec="libx264", audio_codec="aac", verbose=False, logger=None)
