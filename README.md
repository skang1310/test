# Shorts Automation Service

YouTube Shorts 자동 생성 및 업로드 웹서비스

## Features

- **AI 스크립트 자동 생성**: 주제/키워드 기반 쇼츠 스크립트 자동 생성 (Claude API 또는 내장 템플릿)
- **TTS 음성 합성**: Google TTS를 이용한 자동 나레이션 생성
- **영상 자동 생성**: 자막 + 오디오 합성으로 쇼츠 영상 자동 제작 (1080x1920)
- **YouTube 업로드**: OAuth2 연동으로 원클릭 YouTube 업로드
- **자동 파이프라인**: 스크립트 → TTS → 영상 생성까지 원클릭 자동화
- **프로젝트 관리**: 다수의 쇼츠 프로젝트를 대시보드에서 관리

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure environment variables
cp .env.example .env

# Run the server
python main.py
```

Open http://localhost:8000 in your browser.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/projects/` | List all projects |
| POST | `/api/projects/` | Create a new project |
| PUT | `/api/projects/{id}` | Update a project |
| DELETE | `/api/projects/{id}` | Delete a project |
| POST | `/api/generate/script` | Generate a script |
| POST | `/api/generate/script/{id}` | Generate and save script to project |
| POST | `/api/generate/tts/{id}` | Generate TTS audio |
| POST | `/api/generate/video/{id}` | Generate video |
| POST | `/api/generate/full-pipeline/{id}` | Run full automation pipeline |
| GET | `/api/youtube/status` | Check YouTube connection |
| GET | `/api/youtube/auth` | Start YouTube OAuth flow |
| POST | `/api/youtube/upload` | Upload video to YouTube |

## Configuration

Set the following in `.env`:

- `ANTHROPIC_API_KEY` - For AI script generation (optional, uses templates without it)
- `YOUTUBE_CLIENT_ID` / `YOUTUBE_CLIENT_SECRET` - For YouTube upload feature
