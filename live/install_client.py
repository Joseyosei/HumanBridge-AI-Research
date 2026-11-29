from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[1]
src=root/"node_modules"/"livekit-client"/"dist"/"livekit-client.umd.min.js"
target=root/"live"/"vendor"/src.name
if not src.is_file():
    raise SystemExit("Install livekit-client@2.25.0 with npm first.")
target.parent.mkdir(exist_ok=True)
shutil.copyfile(src,target)
print("Local LiveKit browser bundle installed.")
