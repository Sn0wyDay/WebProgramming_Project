# RE:VERSE

가사에 감상을 남기고 친구와 나누는 웹 서비스입니다. 홈에서 곡을 찾고 구절을 골라 감상을 작성할 수 있습니다. 작성한 글은 해당 가사 아래에 표시됩니다.

## 실행

Python 3.9 이상이 필요합니다. macOS에서는 저장소의 `REVERSE 실행.command`를 더블 클릭하면 의존성을 설치하고 브라우저를 엽니다. 이미 실행 중인 RE:VERSE가 있으면 그 서버를 사용합니다. 새로 서버를 켰다면 실행 창에서 Ctrl+C로 종료할 수 있습니다.

터미널에서 실행할 때는 저장소 루트에서 다음 명령을 입력합니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Windows에서는 가상환경 활성화 명령을 `.venv\Scripts\activate`로 바꿉니다. 서버가 시작되면 [http://127.0.0.1:5001](http://127.0.0.1:5001)에 접속합니다. Flask가 웹 화면과 JSON API를 함께 제공하므로 기능을 사용하려면 서버가 실행 중이어야 합니다.

로컬에서는 SQLite를 사용합니다. 실행할 때 마이그레이션이 적용되며, 첫 실행에 필요한 DB와 세션 키를 생성합니다. `.env`나 API 키 없이 실행할 수 있습니다. 포트를 바꾸거나 별도 설정을 쓰려면 [`.env.example`](.env.example)을 참고하세요. 처음 라이브러리를 설치하거나 외부 자료를 검색할 때는 인터넷 연결이 필요합니다.

## 화면과 기능

| 화면 | 할 수 있는 일 |
| --- | --- |
| 홈과 곡 상세 | 최근 기록 확인, 곡·가수 검색, 가사와 평론 읽기, 구절별 감상 작성, 별점과 북마크 저장 |
| 친구 | 가입한 사용자 검색, 친구 요청·취소·수락·거절·해제, 친구가 공개한 감상 읽기 |
| AI 리포트 | 내 별점 상위 곡과 코멘트를 많이 남긴 가수 확인, 내 기록이나 선택한 곡·장르를 바탕으로 새 음악 찾기 |
| 나의 기록과 내 계정 | 작성한 감상과 곡 검색, 감상 편집·삭제, 프로필 이름 수정 |

홈의 **추가**에서 **외부 음악**을 선택하면 곡명이나 가수명으로 MusicBrainz를 검색합니다. 결과는 한 페이지에 20곡씩 표시합니다. **저장된 음악·가사**로 바꾸면 서버에 이미 저장한 곡과 가사를 검색합니다.

감상을 쓸 때 **나만 보기** 또는 **친구에게 공개**를 선택할 수 있습니다. 친구 공개 감상은 친구 요청이 수락된 계정에서 볼 수 있습니다. 일반 창과 시크릿 창에서 서로 다른 계정으로 접속하면 이 흐름을 시연할 수 있습니다.

## 외부 데이터

| 데이터 | 제공처 |
| --- | --- |
| 곡·가수·앨범 정보, 추천 후보 | [MusicBrainz API](https://musicbrainz.org/doc/MusicBrainz_API) · [서버 소스](https://github.com/metabrainz/musicbrainz-server) |
| 가사 | [LRCLIB API](https://lrclib.net/docs) · [서버 소스](https://github.com/tranxuanthang/lrclib) |
| 앨범 표지 | [Cover Art Archive API](https://musicbrainz.org/doc/Cover_Art_Archive/API) · [서버 소스](https://github.com/metabrainz/artwork-redirect) |
| 평론 | [IZM](https://www.izm.co.kr/) · [HTML 파서 Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/) |
| 연말 선정글 | [HELLOKPOP](https://www.hellokpop.com/review/2025-in-review-day-3-the-honorable-mentions/) · [WordPress REST API](https://developer.wordpress.org/rest-api/reference/posts/) |

리포트의 음악 추천은 MusicBrainz에서 후보를 검색합니다. 서버는 곡을 MusicBrainz 녹음 ID로 식별하고, 같은 ID의 곡을 다시 선택하면 기존 항목을 사용합니다.

가사는 곡명·가수·앨범·재생시간을 대조해 연결합니다. 가사가 없는 경우, 확인이 필요한 후보가 있는 경우, 제공처에 연결하지 못한 경우를 화면에서 구분합니다. 가사 갱신에 실패해도 기존 가사와 감상은 보존됩니다.

평론은 가수와 곡·앨범 정보를 확인해 연결합니다. 작성자, 짧은 발췌와 원문 링크를 표시합니다. HELLOKPOP 자료는 확인된 선정 항목을 연말 선정글로 표시합니다. 표지를 구할 수 없으면 기본 이미지를 사용합니다. 외부 제공처의 서버 코드와 음악·가사·이미지의 이용 권한은 각각 따로 확인해야 합니다.

검색·가사·평론·표지 조회는 작업 대기열에서 처리합니다. 이미 저장한 곡이나 가사는 DB에서 먼저 읽습니다. 공개 응답은 24시간, 빈 결과는 5분 동안 재사용합니다. 외부 서버에 연결할 수 없으면 최대 7일 전에 받은 자료를 안내와 함께 표시합니다. 조회 상태와 API 세부 규칙은 [홈·곡 상세 통합 문서](docs/HOME_HANDOFF.md)에 정리했습니다.

## 로컬 데이터

| 경로 | 저장 내용 |
| --- | --- |
| `instance/preview.db` | 계정, 세션, 친구 관계, 감상, 별점, 저장한 곡 |
| `instance/provider-cache.sqlite3` | 공개 API 응답, 가수 별칭, 호출 대기 상태 |
| `instance/resource-jobs.sqlite3` | 외부 자료 조회 작업 |
| `instance/artwork/` | 확인한 앨범 표지 파일 |
| `instance/.secret-key` | 로컬 세션 키 |

`instance/`는 Git에서 제외됩니다. 개인 기록을 보관하려면 `preview.db`를 함께 보관하세요. 로컬 시작 시 데모용 팀 프로필과 제공 가사가 준비됩니다. 새 계정의 개인 감상과 별점은 사용자가 직접 작성합니다. 비밀번호는 해시로 저장하며, 기록을 변경하는 요청에는 로그인과 CSRF 검사를 적용합니다.

## 테스트와 시연 준비

```sh
pip install -r requirements-dev.txt
python -m pytest -q
```

자동화 테스트는 임시 SQLite DB와 모의 외부 응답을 사용합니다. 실제 API 조회를 다시 확인하려면 인터넷에 연결한 뒤 실행하세요.

```sh
python -m scripts.verify_music
python -m scripts.verify_lyrics
python -m scripts.verify_reviews
python -m scripts.verify_editorial_sources
python -m scripts.verify_provider_cache
python -m scripts.verify_resource_pipeline
```

`verify_resource_pipeline`에 `--serve`를 붙이면 확인 후 별도 시험 서버를 5003번 포트에서 엽니다. 이미 등록한 곡의 자료만 시연 전에 준비하려면 아래 명령을 사용합니다. 이 작업은 별점이나 감상을 만들지 않습니다.

```sh
python -m scripts.prepare_catalog
python -m scripts.prepare_catalog --fetch --song-id 5
python -m scripts.prepare_catalog --fetch --limit 10
```

## 개발 문서

- [홈·곡 상세 통합과 API](docs/HOME_HANDOFF.md)
- [친구 기능 통합 기록](FRIENDS_INTEGRATION.md)
- [홈 구현 및 검증 기록](IMPLEMENTATION_STATUS.md)
- [나의 기록·내 계정 화면 설계](docs/design/records-account-system.md)
- [데이터베이스 마이그레이션](migrations/README)
