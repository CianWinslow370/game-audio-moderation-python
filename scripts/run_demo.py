import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.game_audio_service import choose_action, ensure_bucket, presign_audio


def main() -> None:
    bucket = os.environ.get("INFRAI_AUDIO_BUCKET", "game-audio")
    ensure_bucket(bucket)
    upload_url = presign_audio(bucket, "sessions/demo.wav")
    decision = choose_action("player-42", "That was a great round; queue the replay.")
    print(f"upload URL received: {upload_url[:48]}...")
    print(f"moderation queue action: {decision.action} ({decision.reason})")


if __name__ == "__main__":
    main()
