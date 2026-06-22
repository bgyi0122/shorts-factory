"""업로드 스크립트 (기본 비활성 / 검수 승인 후 수동 실행).

검수 폴더의 review.json 에서 status 를 "approved" 로 바꾼 항목만 업로드한다.
처음 실행하면 OAuth 인증 창이 뜬다 (client_secret.json 필요).

사용:
  python upload.py data/review/<video_id>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def upload(review_dir: str) -> None:
    d = Path(review_dir)
    review = json.loads((d / "review.json").read_text(encoding="utf-8"))

    if review.get("status") != "approved":
        print(f"status 가 'approved' 가 아닙니다 (현재: {review.get('status')}). "
              "검수 후 review.json 의 status 를 approved 로 바꾸세요.")
        return
    if review["source"].get("license") != "creativeCommon":
        print("⚠ 라이선스가 creativeCommon 이 아닙니다. 저작권 확인 전 업로드 중단.")
        return

    # --- 실제 업로드 (google-api-python-client + OAuth) ---
    # 활성화하려면 .env 의 YOUTUBE_CLIENT_SECRET_FILE 설정 후 아래 주석 해제.
    #
    # from google_auth_oauthlib.flow import InstalledAppFlow
    # from googleapiclient.discovery import build
    # from googleapiclient.http import MediaFileUpload
    #
    # flow = InstalledAppFlow.from_client_secrets_file(
    #     "client_secret.json", ["https://www.googleapis.com/auth/youtube.upload"])
    # creds = flow.run_local_server(port=0)
    # yt = build("youtube", "v3", credentials=creds)
    # meta = review["metadata"]
    # body = {
    #     "snippet": {
    #         "title": meta["title"],
    #         "description": meta["description"] + "\n\n" + " ".join(meta["hashtags"]),
    #         "tags": [t.lstrip("#") for t in meta["hashtags"]],
    #         "categoryId": "23",
    #     },
    #     "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
    # }
    # media = MediaFileUpload(str(d / "final.mp4"), resumable=True)
    # resp = yt.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    # print("업로드 완료:", resp["id"])

    print("업로드 코드는 안전을 위해 주석 처리돼 있습니다. "
          "upload.py 안의 주석을 해제하고 OAuth(client_secret.json)를 설정하세요.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("사용법: python upload.py data/review/<video_id>")
        sys.exit(1)
    upload(sys.argv[1])
