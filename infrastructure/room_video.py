"""Encode a private, silent time-lapse from actual BAND frames, preserving the originals."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import re

import cv2


def encode(folder):
    frames=sorted(p for p in folder.glob("*.png") if re.fullmatch(r"\d{8}T\d{9}Z\.png",p.name))
    if len(frames)<2:
        raise SystemExit("Need at least two distinct captured room frames.")
    first=cv2.imread(str(frames[0]))
    if first is None:
        raise SystemExit("Unreadable first frame")
    h,w=first.shape[:2]
    h+=h%2
    w+=w%2
    tag=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    target=folder.parent/f"room-timelapse-{tag}.mp4"
    writer=cv2.VideoWriter(str(target),cv2.VideoWriter_fourcc(*"mp4v"),6,(w,h))
    if not writer.isOpened():
        raise SystemExit("No MP4 encoder")
    try:
        for p in frames:
            frame=cv2.imread(str(p))
            if frame is None:
                raise ValueError(f"Cannot read {p.name}")
            fh,fw=frame.shape[:2]
            scale=min(w/fw,h/fh,1)
            if scale<1:
                frame=cv2.resize(frame,(int(fw*scale),int(fh*scale)),interpolation=cv2.INTER_AREA)
                fh,fw=frame.shape[:2]
            top,left=(h-fh)//2,(w-fw)//2
            writer.write(cv2.copyMakeBorder(frame,top,h-fh-top,left,w-fw-left,cv2.BORDER_CONSTANT))
    finally:
        writer.release()
    cap=cv2.VideoCapture(str(target))
    try:
        if not cap.isOpened() or int(cap.get(cv2.CAP_PROP_FRAME_COUNT))!=len(frames) or not cap.read()[0]:
            raise ValueError("Video verification failed")
    finally:
        cap.release()
    print(target, len(frames), "source frames at 6 fps. Private draft, review before sharing.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("name")
    name=cli.parse_args().name
    if not re.fullmatch(r"[a-z][a-z0-9-]{1,14}",name):
        cli.error("Invalid run")
    encode(Path(__file__).resolve().parent/".local/runs"/name/"recording")
