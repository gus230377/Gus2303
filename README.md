# Gustavo AI Studio Mobile

스마트폰 브라우저용 서버 웹앱. ZIP 자체는 안드로이드 앱이 아닙니다.

## 배포 (Streamlit Community Cloud 예시)
1. ZIP을 풀고 GitHub 저장소에 app.py, requirements.txt, packages.txt, .streamlit/config.toml을 업로드합니다. API 키는 업로드하지 마세요.
2. https://share.streamlit.io/ 에서 GitHub 계정으로 로그인하고 Create app → 저장소와 app.py를 선택하여 배포합니다.
3. 배포된 HTTPS 주소를 안드로이드 Chrome에서 열고 메뉴 → 홈 화면에 추가를 선택합니다.
4. 신뢰할 수 있는 개인 접근 제한 서버에서 API 키를 입력합니다. 공개 배포는 피하세요. 무료 호스팅은 CPU/RAM 제한으로 영상 생성에 실패할 수 있습니다.
5. 첫 테스트는 주제 1개, 언어 1개, low 품질을 권장합니다. 완료 후 MP4 저장 버튼을 누릅니다.

기본값: AI 부업, 한국어와 스페인어, 주제 3개(총 6개 영상), 1080x1920, 60초, 실사 AI 이미지 6장/주제. 자동 업로드 및 예약 기능 없음. API 호출 비용 별도. 서버에서 영상 생성하며 결과는 세션에 임시 보관됩니다. 브라우저를 닫기 전에 저장하세요. 실제 API 연결 및 호스팅 테스트는 미완료입니다.

직접 서버 실행: pip install -r requirements.txt; streamlit run app.py. Linux에서는 fonts-noto-cjk 패키지를 설치하세요.
