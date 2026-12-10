"""Split the stored uniform desk-video samples in acquisition order."""
from pathlib import Path


def split(images: Path):
    video = sorted((images / "video").glob("*.jpg"))
    photos = sorted((images / "photos").glob("*.jpg"))
    if len(video) != 160 or len(photos) != 6:
        raise ValueError("Expected the original 160 video samples and six wide photos")
    held = video[28:36] + video[76:84] + video[124:132] + photos[-2:]
    return sorted(set(video + photos) - set(held)), held
