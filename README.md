# shorts-factory

일본어 자막 쇼츠를 **AI 에이전트 파이프라인**으로 반자동 제작한다. 소싱→편집→자막→메타데이터까지 자동으로 만들고, **사람이 검수·승인한 뒤** 업로드한다.

## ⚠️ 저작권 안내 (꼭 읽기)
- 기본값은 **CC(Creative Commons) 라이선스 영상만** 소싱하도록 잠겨 있다 (`creative_commons_only: true`). 함부로 끄지 말 것.
- CC 영상도 **원작 크레딧 표기**가 조건이며, 메타데이터에 출처를 자동 삽입한다.
- 단순 자막/컷 편집은 저작권 분쟁·채널 정지 위험이 있다. 리액션·해설 등 **변형성**을 더하는 걸 권장.
- 최종 책임은 업로더에게 있다. 검수 단계의 체크리스트를 반드시 확인할 것.

## 파이프라인
```
소싱(CC검색+적합도점수) → 다운로드 → 편집(9:16) → 자막(전사·일본어번역·굽기) → 메타데이터 → 검수패키지
```
각 단계는 `shorts_factory/agents/` 안의 독립 에이전트다.

## 설치
```bash
cd ~/shorts-factory
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # yt-dlp, faster-whisper 포함
cp .env.example .env                      # 키 입력: ANTHROPIC_API_KEY, YOUTUBE_API_KEY
```
ffmpeg는 시스템에 이미 설치돼 있어야 한다 (확인됨: 4.2.7).
일본어 자막 폰트(Noto Sans CJK JP)가 없으면 `sudo apt install fonts-noto-cjk`.

## 사용
```bash
# 1) 소싱 후보만 미리보기 (영상 안 받음)
python -m shorts_factory source

# 2) 전체 파이프라인 — 상위 3개 처리해 검수 패키지 생성
python -m shorts_factory run --limit 3

# 3) data/review/<video_id>/review.json 확인 → status 를 "approved" 로 수정

# 4) 승인본 업로드 (기본 비활성, upload.py 주석 해제 + OAuth 설정 필요)
python upload.py data/review/<video_id>
```

## 설정 (`config.yaml`)
- `channel.topic` — 자막/해시태그가 "주제에서 벗어나지 않게" 판단하는 기준
- `sourcing.queries` / `min_score` — 검색어와 통과 컷
- `editing.fit_mode` — `blur`(배경 블러) 또는 `crop`(가운데 크롭)
- `subtitle.whisper_model` — 전사 정확도/속도 트레이드오프
- `llm.model` / `judge_model` — Claude 모델 선택

## 구조
```
shorts_factory/
  config.py        설정 로딩
  llm.py           Claude 래퍼 (text/json)
  pipeline.py      오케스트레이터
  agents/
    sourcing.py    CC 영상 검색 + 적합도 점수
    editing.py     9:16 세로 변환
    subtitle.py    전사→일본어 번역→ASS 자막 굽기
    metadata.py    제목/해시태그/설명
    review.py      검수 패키지 생성
  utils/
    download.py    yt-dlp
    ffmpeg.py      변환/자막 굽기
upload.py          승인본 업로드 (비활성 stub)
```
